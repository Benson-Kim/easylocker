"""No seller books without having agreed to the text in force, and nobody can say later that it
was another one."""

from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from hashlib import sha256
from threading import Barrier
from uuid import uuid4

import pytest
from devdb.identity import done, moment, refusal

from app.features.identity.domain.notices import Notice

NOT_AGREED = (409, "terms_not_agreed")
MISSING = (409, "terms_missing")


class Texts:
    def __init__(self, market) -> None:
        self.market = market
        self.first, self.second = market.two_of_operations()

    def fresh(self) -> None:
        self.first, self.second = self.market.two_of_operations()

    def later(self, days, *sellers):
        """Everybody was signed out meanwhile."""
        service, market = self.market.service, self.market
        service.clock.advance(timedelta(days=days))
        market.admin, market.operations = map(
            service.sign_in_again, (market.admin, market.operations)
        )
        self.fresh()
        return [service.sign_in_again(seller) for seller in sellers]

    def write(self, words="We carry it.", person=None, **more):
        body = {
            "text_en": words,
            "text_sw": f"{words} Kwa Kiswahili.",
            "what_changed": "All of it",
            "approved_reference": "Folder 9",
            **more,
        }
        return (person or self.first).send("POST", "/terms", body)

    def step(self, name, terms, person=None):
        person = person or self.second
        return person.send("POST", f"/terms/{terms['id']}/{name}", {"version": terms["version"]})

    def published(self, words="We carry it.", **more):
        return done(self.step("publish", done(self.write(words, **more))))

    def agree(self, seller, terms, language="en", text=None):
        text = text or terms[f"text_{language}"]
        body = {"language": language, "digest": sha256(text.encode()).hexdigest()}
        return seller.send("POST", f"/terms/{terms['id']}/agree", body)

    def told(self) -> list[str]:
        self.market.deliver_events()
        self.market.service.deliver_codes()
        heard = self.market.service.phone.notices
        found = [phone for phone, kind in heard if kind is Notice.SELLER_TERMS]
        heard.clear()
        return sorted(found)


@pytest.fixture
def texts(market, database):
    """Nothing is published, and nobody has agreed to anything."""
    switch = "ALTER TABLE organisation_member {} TRIGGER test_papers"
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(switch.format("DISABLE"))
    yield Texts(market)
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(switch.format("ENABLE"))


def booking(market, seller):
    return seller.send("POST", "/parcels", market.to_point(seller, market.place()))


def test_nobody_books_before_there_are_terms_and_they_agreed(market, texts) -> None:
    seller = market.seller()
    for _ in range(2):
        assert refusal(booking(market, seller)) == MISSING
    terms = texts.published()
    for _ in range(2):
        assert refusal(booking(market, seller)) == NOT_AGREED
    shown = done(seller.get("/terms/in-force?language=sw"))
    assert (shown["id"], shown["number"]) == (terms["id"], 1)
    done(texts.agree(seller, terms, "sw", shown["text"]))
    done(texts.agree(seller, terms))
    done(booking(market, seller))
    [kept] = done(seller.get("/terms/acceptances"))["items"]
    assert (kept["number"], kept["language"], kept["digest"]) == (1, "sw", shown["digest"])
    assert refusal(booking(market, market.seller("Duka la Pili"))) == NOT_AGREED


def test_the_text_is_there_before_somebody_registers(market, texts) -> None:
    client = market.service.client
    assert client.get("/terms/in-force").status_code == 404
    texts.published("Plain <b>words</b>")
    seen = client.get("/terms/in-force").json()
    assert seen["text"] == "Plain <b>words</b>"
    assert "approved_reference" not in seen
    draft = done(texts.write("Not yet"))
    assert client.get(f"/terms/published/{draft['id']}").status_code == 404
    assert client.get("/terms/coming").status_code == 404


def test_one_writes_and_another_publishes_exactly_that(market, texts) -> None:
    draft = done(texts.write())
    assert refusal(texts.step("publish", draft, texts.first)) == (403, "second_person_needed")
    assert refusal(texts.write("Another")) == (409, "draft_exists")
    market.service.clock.advance(timedelta(minutes=16))
    assert refusal(texts.step("publish", draft)) == (403, "proof_needed")
    texts.fresh()
    published = done(texts.step("publish", draft))
    assert refusal(texts.step("publish", published)) == (409, "terms_status")
    assert refusal(texts.step("withdraw", published)) == (409, "terms_in_force")
    support = market.service.join(market.admin, "support")
    for person in (support, market.seller()):
        assert texts.write(person=person).status_code == 403
        assert texts.step("publish", published, person).status_code == 403
    done(support.get(f"/terms/{published['id']}"))


def at_once(*steps):
    together = Barrier(len(steps))

    def one(step):
        together.wait()
        return step()

    with ThreadPoolExecutor(len(steps)) as pool:
        return list(pool.map(one, steps))


def numbers(query):
    found = query("SELECT number FROM terms WHERE status = 'published' ORDER BY number")
    return [number for (number,) in found]


def test_two_who_write_or_publish_at_once_make_one_text(market, texts, query) -> None:
    third = market.service.join(market.admin, "operations")
    written = at_once(texts.write, lambda: texts.write("Another", third))
    assert sorted(answer.status_code for answer in written) == [201, 409]
    [draft] = [done(answer) for answer in written if answer.is_success]
    done(texts.step("withdraw", draft))

    draft = done(texts.write())
    published = at_once(
        lambda: texts.step("publish", draft), lambda: texts.step("publish", draft, third)
    )
    assert sorted(answer.status_code for answer in published) == [200, 409]
    assert numbers(query) == [1]


def test_two_drafts_published_at_the_same_moment_do_not_both_wait(market, texts, query) -> None:
    """The second one can be written only once the first is no draft any more, so it follows as
    closely as it can."""
    third = market.service.join(market.admin, "operations")
    texts.published()
    draft = done(texts.write("The first"))

    def write_and_publish():
        while not (written := texts.write("The second", third)).is_success:
            assert refusal(written) == (409, "draft_exists")
        return texts.step("publish", done(written), texts.first)

    first, second = at_once(lambda: texts.step("publish", draft), write_and_publish)
    done(first)
    assert refusal(second) == (409, "terms_coming")
    assert numbers(query) == [1, 2]


def test_a_draft_is_nobodys_business_and_words_stay_words(market, texts) -> None:
    seller, words = market.seller(), "<script>alert(1)</script>\n<b>& more</b>"
    draft = done(texts.write(words))
    client = market.service.client
    for _ in range(2):
        assert refusal(texts.agree(seller, draft))[0] == 404
        for path in (f"/terms/published/{draft['id']}", "/terms/in-force", "/terms/coming"):
            assert client.get(path).status_code == 404
        assert seller.get(f"/terms/{draft['id']}").status_code == 403
    published = done(texts.step("publish", draft))
    shown = client.get("/terms/in-force")
    assert shown.json()["text"] == words
    assert shown.headers["content-type"].startswith("application/json")
    assert shown.headers["x-content-type-options"] == "nosniff"
    done(texts.agree(seller, published))


def test_new_terms_are_told_first_and_stop_nothing_on_its_way(market, texts, query) -> None:
    seller, silent = market.seller(), market.seller("Duka la Pili")
    old = texts.published()
    assert texts.told() == sorted([seller.phone, silent.phone])
    for one in (seller, silent):
        done(texts.agree(one, old))
    parcel = done(booking(market, silent))["id"]

    soon = (market.service.clock.now() + timedelta(days=5)).isoformat()
    early = done(texts.write("We carry less.", starts_at=soon))
    assert refusal(texts.step("publish", early)) == (422, "notice_too_short")
    done(texts.step("withdraw", early))
    new = texts.published("We carry less.")
    assert moment(new["starts_at"]) == market.service.clock.now() + timedelta(days=30)
    assert texts.told() == sorted([seller.phone, silent.phone])

    done(booking(market, silent))
    done(texts.agree(seller, new))
    standing = done(seller.get("/terms/standing"))
    assert (standing["agreed"], standing["agreed_to_coming"]) == (True, True)
    other = done(texts.write("We carry nothing."))
    assert refusal(texts.step("publish", other)) == (409, "terms_coming")

    seller, silent = texts.later(30, seller, silent)
    done(booking(market, seller))
    for _ in range(2):
        assert refusal(booking(market, silent)) == NOT_AGREED
    assert refusal(texts.agree(silent, old)) == (409, "terms_replaced")
    cancel = {"version": 1, "reason": "OTHER"}
    version = done(silent.get(f"/parcels/{parcel}"))["version"]
    done(silent.send("POST", f"/parcels/{parcel}/cancel", cancel | {"version": version}))
    assert done(silent.get(f"/terms/published/{old['id']}"))["text"] == "We carry it."
    done(texts.agree(silent, new))
    done(booking(market, silent))


def test_what_comes_next_can_still_be_taken_back(market, texts) -> None:
    seller = market.seller()
    old = texts.published()
    done(texts.agree(seller, old))
    new = texts.published("A mistake")
    done(texts.step("withdraw", new))
    assert refusal(texts.agree(seller, new))[0] == 404
    [seller] = texts.later(31, seller)
    done(booking(market, seller))
    assert texts.published("Better")["number"] == 3


def test_only_who_can_bind_a_seller_agrees_and_only_to_what_they_saw(market, texts) -> None:
    seller = market.seller()
    terms = texts.published()
    wrong = (409, "other_text")
    assert refusal(texts.agree(seller, terms, text="We pay everything")) == wrong
    assert refusal(texts.agree(seller, terms, "sw", terms["text_en"])) == wrong
    helper = market.service.join(seller, "seller_staff")
    assert texts.agree(helper, terms).status_code == 403
    assert texts.agree(texts.first, terms).status_code == 403
    rider = market.service.join(market.admin, "rider")
    assert texts.agree(rider, terms).status_code == 403
    assert refusal(booking(market, seller)) == NOT_AGREED
    done(texts.agree(seller, terms))
    done(booking(market, helper))
    stranger = market.seller("Duka la Pili")
    path = f"/terms/acceptances?organisation_id={seller.organisation_id}"
    assert done(stranger.get(path))["items"] == []
    support = market.service.join(market.admin, "support")
    assert len(done(support.get(path))["items"]) == 1


def test_nobody_changes_what_was_agreed(market, texts, query, database) -> None:
    terms = texts.published()
    seller = market.seller()
    key = str(uuid4())
    body = {"language": "en", "digest": sha256(terms["text_en"].encode()).hexdigest()}
    path = f"/terms/{terms['id']}/agree"
    for _ in range(2):
        done(seller.send("POST", path, body, key=key))
    assert query("SELECT count(*) FROM terms_acceptance") == [(1,)]
    with (
        pytest.raises(Exception, match="terms_acceptance"),
        database.cluster.connect_admin(database.name) as connection,
    ):
        connection.execute("UPDATE terms_acceptance SET digest = repeat('0', 64)")
    trail = query("SELECT action, snapshot::text FROM audit_entry WHERE action LIKE 'terms.%'")
    assert [action for action, _ in trail].count("terms.accepted") == 1
