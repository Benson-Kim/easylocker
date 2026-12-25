import type { sellerEn } from "./seller.en";

/** Drafted during the build. Awaiting a fluent reviewer. */
export const sellerSw: Record<keyof typeof sellerEn, string> = {
  "parcels.view": "Vifurushi vipi",
  "parcels.view.all": "Vyote",
  "parcels.filter.anyPlace": "Mahali popote",
  "parcels.filter.dialog": "Chuja vifurushi",
  "parcels.filter.done": "Onyesha vifurushi",
  "parcels.recipientPays": "Mpokeaji anakulipa {amount}",
  "parcels.paysNothing": "Hakuna",
  "parcels.offline":
    "Hii ni orodha tuliyoiona mara ya mwisho. Kutafuta na kuchuja kunahitaji mtandao.",
  "parcels.noMatchFor.title": "Hakuna kifurushi kinacholingana na “{search}”",
  "parcels.attention.none.title": "Hakuna kinachohitaji uangalizi wako",
  "parcels.attention.none.body":
    "Vifurushi vyenye mzozo, vinavyorudi au vinavyosubiri ada yetu vitaonekana hapa.",

  "demo.screen": "Skrini",
  "demo.screen.shell": "Fremu na orodha ya vifurushi",
  "demo.screen.A2": "A2 Orodha ya vifurushi",
  "demo.state.ready": "Inafanya kazi kawaida",
  "demo.state.loading": "Inapakia",
  "demo.state.empty": "Tupu",
  "demo.state.error": "Hitilafu yenye kumbukumbu",
  "demo.state.noPermission": "Hakuna ruhusa",
  "demo.state.offline": "Nje ya mtandao",
  "demo.state.unreachable": "Haikupakia bila mtandao",
  "demo.state.stale": "Ya zamani, yenye saa",
  "demo.state.edited": "Imehaririwa na mtu mwingine",
  "demo.state.unknown": "Matokeo hayajulikani",
  "demo.state.attention": "Vinahitaji uangalizi",
  "demo.state.filter": "Vichujio viko wazi",
  "demo.state.noMatch": "Hakuna kinacholingana",
};
