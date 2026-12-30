import { m } from "../message";

export const paper = {
  "dead.title": m("If a phone is dead", "Simu ikizima"),
  "dead.SHOP": m("When the shop’s phone does not work", "Simu ya duka isipofanya kazi"),
  "dead.RIDER": m("When your phone does not work", "Simu yako isipofanya kazi"),
  "dead.SHOP.1": m(
    "Use another phone that is paired to this shop.",
    "Tumia simu nyingine iliyounganishwa na duka hili.",
  ),
  "dead.SHOP.2": m(
    "None? A rider brings parcels: write down the 13 numbers, the rider’s name and the time, and both sign.",
    "Hakuna? Mwendeshaji akileta vifurushi: andika tarakimu 13, jina la mwendeshaji na saa, na wote wawili mtie sahihi.",
  ),
  "dead.SHOP.3": m(
    "Customers and sellers: never on paper. They need their code. Call support.",
    "Wateja na wauzaji: kamwe si kwa karatasi. Wanahitaji msimbo wao. Piga simu ya huduma.",
  ),
  "dead.SHOP.4": m(
    "Keep the paper until support says that it is on record.",
    "Tunza karatasi hadi huduma iseme imerekodiwa.",
  ),
  "dead.RIDER.1": m(
    "At a door: do not hand over. Keep the parcel, and call support.",
    "Mlangoni: usikabidhi. Baki na kifurushi, na upige simu ya huduma.",
  ),
  "dead.RIDER.2": m(
    "At a shop or a hub: their phone can take the parcels in. Their record alone is enough.",
    "Dukani au kituoni: simu yao inaweza kupokea vifurushi. Rekodi yao pekee inatosha.",
  ),
  "dead.RIDER.3": m(
    "Their phone is dead too? Write down the 13 numbers and the time, and both sign.",
    "Simu yao pia imezima? Andika tarakimu 13 na saa, na wote wawili mtie sahihi.",
  ),
  "dead.RIDER.4": m(
    "Do not lend your sign-in to anyone, and use nobody else’s.",
    "Usimpe mtu yeyote akaunti yako, wala usitumie ya mwingine.",
  ),
  "dead.say": m(
    "Our phone is broken. Your parcel is safe. I call support now, they can help us.",
    "Simu yetu imeharibika. Kifurushi chako kiko salama. Napiga simu ya huduma sasa, watatusaidia.",
  ),
  "dead.notYet": m(
    "Paper cannot be typed into this app yet",
    "Karatasi haiwezi kuandikwa kwenye programu hii bado",
  ),
  "dead.notYet.line": m(
    "Support puts it on record from what you read out.",
    "Huduma inairekodi kutokana na unachosoma.",
  ),
  "dead.copy": m("Show the list to copy by hand", "Onyesha orodha ya kunakili kwa mkono"),
  "copy.title": m("To copy by hand", "Ya kunakili kwa mkono"),
  "copy.line": m(
    "Write it on paper each morning. The last 5 digits and the shelf are enough to find a parcel.",
    "Iandike kwenye karatasi kila asubuhi. Tarakimu 5 za mwisho na rafu zinatosha kupata kifurushi.",
  ),
  "copy.never": m(
    "Never write a phone number, a code or an amount beside it.",
    "Usiandike kamwe namba ya simu, msimbo wala kiasi cha pesa kando yake.",
  ),
  "copy.none": m("There is nothing to copy", "Hakuna cha kunakili"),
} as const;
