"""Puts on file what everyone needs before they may book, take or carry a parcel, so that a test
about something else need not: papers, and terms that sellers agreed to. Tests about these do
without."""

from collections.abc import Iterator
from contextlib import contextmanager

from devdb.fixtures import Database

ADDED_BY = "00000000-0000-4000-8000-00000000c1a0"
CHECKED_BY = "00000000-0000-4000-8000-00000000c1a1"
TERMS = "00000000-0000-4000-8000-00000000c1a2"

FILE = f"""
CREATE FUNCTION test_clerks() RETURNS void AS $$
  INSERT INTO "user" (id, email, full_name, status, failed_logins, version, created_at, updated_at)
  SELECT id::uuid, id || '@example.test', 'Clerk', 'active', 0, 1, now(), now()
  FROM unnest(ARRAY['{ADDED_BY}', '{CHECKED_BY}']) AS clerk(id) ON CONFLICT DO NOTHING;
$$ LANGUAGE sql SECURITY DEFINER SET search_path = public;

CREATE FUNCTION test_paper(about text, subject uuid, paper text, holder text) RETURNS void AS $$
BEGIN
  PERFORM test_clerks();
  INSERT INTO compliance_paper (id, subject_kind, subject_id, kind, number, number_key, issuer,
    holder_name, valid_from, valid_to, file_reference, licence_classes, status, owner_id, added_by,
    checked_by, checked_at, checked_how, last_confirmed_at, version, created_at, updated_at)
  SELECT gen_random_uuid(), about, subject, paper, 'T' || subject, 'T' || subject, 'Test', holder,
    '2000-01-01', '2100-01-01', 'Folder 1', '{{}}', 'checked', '{ADDED_BY}', '{ADDED_BY}',
    '{CHECKED_BY}', now(), 'asked_issuer', now(), 1, now(), now()
  WHERE NOT EXISTS (SELECT 1 FROM compliance_paper p WHERE p.subject_id = subject
    AND p.kind = paper);
END $$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;

CREATE FUNCTION test_papers() RETURNS trigger AS $$
BEGIN
  IF TG_TABLE_NAME = 'location' THEN
    PERFORM test_paper('location', NEW.id, 'business_permit', 'A shop');
  ELSIF TG_TABLE_NAME = 'organisation' THEN
    IF NEW.kind IN ('carrier', 'operator') THEN
      PERFORM test_paper('organisation', NEW.id, 'courier_licence', NEW.name);
    END IF;
  ELSIF NEW.organisation_kind = 'seller' THEN
    PERFORM test_clerks();
    INSERT INTO terms (id, text_en, text_sw, what_changed, approved_reference, written_by, status,
      number, starts_at, published_by, published_at, version, created_at, updated_at)
    SELECT '{TERMS}', 'Test', 'Jaribio', 'All of it', 'Test', '{ADDED_BY}', 'published', 1,
      '2000-01-01', '{CHECKED_BY}', '2000-01-01', 2, '2000-01-01', '2000-01-01'
    WHERE NOT EXISTS (SELECT 1 FROM terms);
    INSERT INTO terms_acceptance (id, organisation_id, terms_id, accepted_by, language, digest,
      created_at)
    SELECT gen_random_uuid(), NEW.organisation_id, '{TERMS}', NEW.user_id, 'en', repeat('0', 64),
      '2000-01-01' WHERE EXISTS (SELECT 1 FROM terms WHERE id = '{TERMS}') ON CONFLICT DO NOTHING;
  ELSIF EXISTS (SELECT 1 FROM role WHERE id = NEW.role_id AND key = 'rider') THEN
    PERFORM test_paper('rider', NEW.user_id, 'no_motor', 'A rider');
  END IF;
  RETURN NULL;
END $$ LANGUAGE plpgsql SECURITY DEFINER SET search_path = public;
"""  # noqa: S608
TABLES = ("location", "organisation", "organisation_member")


@contextmanager
def papers_on_file(database: Database) -> Iterator[None]:
    """For everything that is added while it is on."""
    with database.cluster.connect_admin(database.name) as connection:
        connection.execute(FILE)
        for table in TABLES:
            connection.execute(
                f"CREATE TRIGGER test_papers AFTER INSERT ON {table}"
                " FOR EACH ROW EXECUTE FUNCTION test_papers()"
            )
    try:
        yield
    finally:
        with database.cluster.connect_admin(database.name) as connection:
            for table in TABLES:
                connection.execute(f"DROP TRIGGER test_papers ON {table}")
            connection.execute("DROP FUNCTION test_papers()")
            connection.execute("DROP FUNCTION test_paper(text, uuid, text, text)")
            connection.execute("DROP FUNCTION test_clerks()")
