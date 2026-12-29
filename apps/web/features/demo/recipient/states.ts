import type { PageId } from "../../recipient/view";

interface Named {
  en: string;
  sw: string;
}

interface PageStates {
  label: Named;
  states: Readonly<Record<string, Named>>;
}

/** Every state of every page for the person who gets a parcel. The first is shown when none is named. */
export const recipientStates = {
  find: {
    label: { en: "Find my parcel", sw: "Tafuta kifurushi changu" },
    states: {
      ready: { en: "Ready", sw: "Tayari" },
      noMatch: { en: "The numbers do not match", sw: "Nambari hazilingani" },
      mistyped: { en: "One digit is wrong", sw: "Tarakimu moja si sahihi" },
      tooMany: { en: "Too many tries", sw: "Majaribio mengi" },
      oldLink: { en: "The link no longer works", sw: "Kiungo hakifanyi kazi" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
      notAvailable: { en: "Not available yet", sw: "Bado haipatikani" },
    },
  },
  link: {
    label: { en: "A link from the seller", sw: "Kiungo kutoka kwa muuzaji" },
    states: {
      ready: { en: "Ready", sw: "Tayari" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  parcel: {
    label: { en: "My parcel", sw: "Kifurushi changu" },
    states: {
      booked: { en: "Booked: not left yet", sw: "Kimesajiliwa: hakijaondoka" },
      right: { en: "You said it is right", sw: "Ulisema ni sahihi" },
      packed: { en: "Ready: packed, not left yet", sw: "Kimefungashwa, hakijaondoka" },
      onWay: { en: "On the way", sw: "Kiko njiani" },
      atHub: { en: "At a hub", sw: "Kiko kituo kikuu" },
      late: { en: "Later than we said", sw: "Kimechelewa" },
      question: { en: "A question is waiting", sw: "Swali linasubiri" },
      address: { en: "Door delivery: check the address", sw: "Mlangoni: hakikisha mahali" },
      rider: { en: "A rider is bringing it", sw: "Rider anakileta" },
      missed: { en: "A rider could not deliver", sw: "Rider hakuweza kufikisha" },
      missedNoRecord: {
        en: "Could not deliver, and no call on record",
        sw: "Hakikufikishwa, hakuna rekodi ya simu",
      },
      refused: {
        en: "Somebody wrote that it is not wanted",
        sw: "Mtu ameandika kwamba hakitakiwi",
      },
      locked: { en: "The code is locked", sw: "Msimbo umefungwa" },
      shopOut: { en: "The shop is out of use", sw: "Duka halitumiki kwa sasa" },
      stands: { en: "The time stands still", sw: "Muda umesimama" },
      maybe: { en: "Only one side has recorded it", sw: "Upande mmoja tu umerekodi" },
      atShop: { en: "At the pickup point", sw: "Kiko kituo cha kuchukulia" },
      atShopPay: {
        en: "At the pickup point, and the seller must be paid",
        sw: "Kiko kituoni, na muuzaji alipwe",
      },
      lastDay: { en: "The last day", sw: "Siku ya mwisho" },
      delivered: { en: "Handed over", sw: "Kilikabidhiwa" },
      disputed: { en: "You reported a problem", sw: "Uliripoti tatizo" },
      expired: { en: "The time has passed", sw: "Muda umeisha" },
      returning: { en: "Going back", sw: "Kinarudi" },
      returned: { en: "Back with the seller", sw: "Kimerudi kwa muuzaji" },
      held: { en: "Held by us", sw: "Tunakihifadhi" },
      cancelled: { en: "Cancelled before it left", sw: "Kilighairiwa" },
      lost: { en: "Lost", sw: "Kimepotea" },
      damaged: { en: "Damaged", sw: "Kimeharibika" },
      disposed: { en: "Disposed of", sw: "Kimeondolewa" },
      unknown: { en: "A status this page does not know", sw: "Hali isiyojulikana" },
      old: { en: "Old news", sw: "Habari za zamani" },
      otherMoving: { en: "Seen by someone else: on its way", sw: "Mtu mwingine: njiani" },
      otherWaiting: { en: "Seen by someone else: waiting", sw: "Mtu mwingine: kinasubiri" },
      otherWrong: {
        en: "Seen by someone else: digits do not match",
        sw: "Mtu mwingine: hazilingani",
      },
      otherEnded: { en: "Seen by someone else: ended", sw: "Mtu mwingine: kimeisha" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  collect: {
    label: { en: "Collect at a pickup point", sw: "Chukua kituoni" },
    states: {
      ready: { en: "Open now", sw: "Pamefunguliwa" },
      closed: { en: "Closed now", sw: "Pamefungwa sasa" },
      holiday: { en: "Closed for a special day", sw: "Pamefungwa siku maalum" },
      noNetwork: { en: "The shop has no network", sw: "Duka halina mtandao" },
      outOfUse: { en: "The shop cannot give out parcels", sw: "Duka haliwezi kutoa vifurushi" },
      stands: { en: "The time stands still", sw: "Muda umesimama" },
      lastDay: { en: "The last day", sw: "Siku ya mwisho" },
      locked: { en: "The code is locked", sw: "Msimbo umefungwa" },
      pay: {
        en: "The seller must be paid, and it stays closed",
        sw: "Muuzaji alipwe, na hakifunguliwi",
      },
      look: { en: "You may look inside first", sw: "Unaweza kuangalia ndani" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  code: {
    label: { en: "Get my code again", sw: "Nipate msimbo tena" },
    states: {
      ready: { en: "Send it again", sw: "Tuma tena" },
      sent: { en: "Sent", sw: "Umetumwa" },
      notCome: { en: "It has not come", sw: "Haujafika" },
      arrived: { en: "The network says it arrived", sw: "Mtandao unasema umefika" },
      failed: { en: "It did not arrive", sw: "Haukufika" },
      tooOften: { en: "Sent too many times", sw: "Umetumwa mara nyingi" },
      locked: { en: "Too many wrong codes", sw: "Misimbo mingi isiyo sahihi" },
      notYet: { en: "No code yet", sw: "Bado hakuna msimbo" },
      newCode: { en: "A new code replaced the old one", sw: "Msimbo mpya" },
      cannotSend: { en: "Our side cannot send", sw: "Hatuwezi kutuma" },
      loading: { en: "Loading", sw: "Inapakia" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  refuse: {
    label: { en: "I did not order this", sw: "Sikuagiza hiki" },
    states: {
      ready: { en: "Before you refuse", sw: "Kabla ya kukataa" },
      done: { en: "Refused", sw: "Umekikataa" },
      tooLate: { en: "It has already left", sw: "Tayari kimeondoka" },
      already: { en: "Already cancelled", sw: "Tayari kimeghairiwa" },
      unknown: { en: "No answer yet", sw: "Bado hakuna jibu" },
      loading: { en: "Loading", sw: "Inapakia" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  messages: {
    label: { en: "Language and messages", sw: "Lugha na ujumbe" },
    states: {
      ready: { en: "Ready", sw: "Tayari" },
      saved: { en: "Saved", sw: "Imehifadhiwa" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  realSms: {
    label: { en: "Is this SMS real?", sw: "SMS hii ni ya kweli?" },
    states: {
      ready: { en: "With a parcel open", sw: "Kifurushi kikiwa wazi" },
      general: { en: "With no parcel open", sw: "Bila kifurushi" },
      notListed: { en: "It is not on the list", sw: "Haiko kwenye orodha" },
      empty: { en: "Nothing sent yet", sw: "Hakuna kilichotumwa" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  door: {
    label: { en: "Where to bring it", sw: "Mahali pa kukileta" },
    states: {
      ready: { en: "Is this right?", sw: "Ni sahihi?" },
      lastTime: { en: "We know a place from last time", sw: "Tunajua mahali pa mara iliyopita" },
      correct: { en: "Correct it", sw: "Rekebisha" },
      noPosition: { en: "The phone does not share its position", sw: "Simu haionyeshi ilipo" },
      widePosition: { en: "The position is not exact", sw: "Mahali hapajulikani vizuri" },
      missing: { en: "Nothing was written", sw: "Hakuna kilichoandikwa" },
      confirmed: { en: "Confirmed", sw: "Imethibitishwa" },
      riderLeft: { en: "The rider has already left", sw: "Rider ameondoka" },
      sellerPin: { en: "The seller already placed the pin", sw: "Muuzaji aliweka kwenye ramani" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  rider: {
    label: { en: "The rider is coming", sw: "Rider anakuja" },
    states: {
      ready: { en: "The rider is coming", sw: "Rider anakuja" },
      noPhoto: { en: "No photo", sw: "Hakuna picha" },
      changed: { en: "Your rider has changed", sw: "Rider amebadilika" },
      spot: { en: "Meet at a different spot", sw: "Kutana mahali pengine" },
      spotSent: { en: "The spot was sent", sw: "Mahali pametumwa" },
      spotSeen: { en: "The rider has seen the spot", sw: "Rider ameona mahali" },
      payDoor: { en: "The seller must be paid at the door", sw: "Muuzaji alipwe mlangoni" },
      notComing: { en: "No longer out for delivery", sw: "Hakiletwi tena" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  missed: {
    label: { en: "We could not deliver", sw: "Hatukuweza kufikisha" },
    states: {
      ready: { en: "No answer, and we have a record", sw: "Hakujibiwa, kuna rekodi" },
      noRecord: { en: "No answer, but no record of a call", sw: "Hakujibiwa, hakuna rekodi" },
      denied: { en: "You say the rider did not come", sw: "Unasema rider hakuja" },
      notFound: { en: "Could not find the place", sw: "Hakupata mahali" },
      refused: { en: "You refused it", sw: "Ulikikataa" },
      didNotRefuse: { en: "You did not refuse it", sw: "Hukukikataa" },
      goesBack: { en: "You refused it, and it goes back", sw: "Ulikataa, kinarudi" },
      notSafe: { en: "Not safe to stop", sw: "Si salama kusimama" },
      placeClosed: { en: "The place was closed", sw: "Pamefungwa" },
      again: { en: "We try again", sw: "Tutajaribu tena" },
      lastTry: { en: "One try left", sw: "Jaribio moja limebaki" },
      noneLeft: { en: "No tries left", sw: "Hakuna jaribio lililobaki" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  place: {
    label: { en: "A different place", sw: "Mahali pengine" },
    states: {
      ready: { en: "The place is full", sw: "Mahali pamejaa" },
      other: { en: "You looked at another place", sw: "Uliangalia mahali pengine" },
      closed: { en: "The place has closed", sw: "Mahali pamefungwa" },
      asked: { en: "You ask for another place", sw: "Unaomba mahali pengine" },
      fromDoor: { en: "From your door to a shop", sw: "Kutoka mlangoni hadi dukani" },
      done: { en: "You said yes", sw: "Ulikubali" },
      otherDone: { en: "You said yes to the other place", sw: "Ulikubali mahali pengine" },
      doorDone: { en: "From your door to a shop: done", sw: "Kutoka mlangoni: tayari" },
      kept: { en: "You said no", sw: "Ulikataa" },
      filledUp: { en: "It filled up while you chose", sw: "Pamejaa ukichagua" },
      arrived: { en: "It has already arrived", sw: "Tayari kimefika" },
      pay: { en: "You will pay the seller", sw: "Utamlipa muuzaji" },
      waiting: { en: "You have not answered", sw: "Hujajibu" },
      noPlace: { en: "No other place is open", sw: "Hakuna mahali pengine" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  time: {
    label: { en: "More time", sw: "Muda zaidi" },
    states: {
      ready: { en: "More time, free", sw: "Muda zaidi, bure" },
      given: { en: "Given", sw: "Umepewa" },
      noSpace: { en: "The shop has no space", sw: "Duka halina nafasi" },
      most: { en: "No more time can be given", sw: "Hakuna muda zaidi" },
      passed: { en: "The time has passed", sw: "Muda umeisha" },
      paused: { en: "The days are not being counted", sw: "Siku hazihesabiwi" },
      check: { en: "First change from a new phone", sw: "Badiliko la kwanza kwa simu mpya" },
      noAnswer: { en: "No answer from the server", sw: "Hakuna jibu kutoka kwa seva" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  someone: {
    label: { en: "Someone else will collect", sw: "Mtu mwingine atakichukua" },
    states: {
      ready: { en: "Name the person", sw: "Taja mtu" },
      shortName: { en: "The name is too short", sw: "Jina ni fupi" },
      allowed: { en: "Allowed", sw: "Ameruhusiwa" },
      changeName: { en: "Change the name", sw: "Badilisha jina" },
      removeAsk: { en: "Before removing", sw: "Kabla ya kuondoa" },
      removed: { en: "Removed", sw: "Ameondolewa" },
      collected: { en: "Already collected", sw: "Tayari kimechukuliwa" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  payment: {
    label: { en: "Paying the seller", sw: "Kumlipa muuzaji" },
    states: {
      ready: { en: "Before you pay", sw: "Kabla ya kulipa" },
      noName: { en: "The till name is not checked", sw: "Jina la till halijahakikiwa" },
      atDoor: { en: "Paying at the door", sw: "Kulipa mlangoni" },
      waiting: { en: "You say you have paid", sw: "Unasema umelipa" },
      silent: { en: "No answer after 15 minutes", sw: "Hakuna jibu baada ya dakika 15" },
      confirmed: { en: "The seller confirmed", sw: "Muuzaji amethibitisha" },
      notArrived: { en: "The seller says it has not arrived", sw: "Muuzaji anasema hazijafika" },
      waived: { en: "The seller let it go without payment", sw: "Muuzaji ameachilia bila malipo" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  report: {
    label: { en: "Report a problem", sw: "Ripoti tatizo" },
    states: {
      ready: { en: "Before it is collected", sw: "Kabla ya kuchukuliwa" },
      delivered: { en: "After it was handed over", sw: "Baada ya kukabidhiwa" },
      nothingChosen: { en: "Nothing was chosen", sw: "Hakuna kilichochaguliwa" },
      notMe: { en: "I did not get this parcel", sw: "Sikupokea kifurushi hiki" },
      tell: { en: "Tell us more", sw: "Tueleze zaidi" },
      photoLarge: { en: "A photo is too large", sw: "Picha ni kubwa mno" },
      payment: { en: "A question about payment", sw: "Swali kuhusu malipo" },
      sent: { en: "Sent", sw: "Imetumwa" },
      open: { en: "A report is already open", sw: "Ripoti tayari iko wazi" },
      late: { en: "Reported later", sw: "Imeripotiwa baadaye" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      photosFailed: { en: "With photos: not sent", sw: "Na picha: haikutumwa" },
      noAnswer: { en: "With photos: no answer", sw: "Na picha: hakuna jibu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
  myReport: {
    label: { en: "My report", sw: "Ripoti yangu" },
    states: {
      ready: { en: "We need something from you", sw: "Tunahitaji kitu kutoka kwako" },
      open: { en: "Sent, nobody has read it yet", sw: "Imetumwa, haijasomwa" },
      working: { en: "Being worked on", sw: "Inashughulikiwa" },
      noteSent: { en: "Your answer was sent", sw: "Jibu lako limetumwa" },
      answered: { en: "Answered", sw: "Imejibiwa" },
      closed: { en: "Closed", sw: "Imefungwa" },
      loading: { en: "Loading", sw: "Inapakia" },
      error: { en: "Error", sw: "Hitilafu" },
      offline: { en: "Offline", sw: "Hakuna mtandao" },
    },
  },
} as const satisfies Record<PageId, PageStates>;

export type StatesOf<Page extends PageId> = keyof (typeof recipientStates)[Page]["states"];

export const stateNames = (page: PageId): string[] => Object.keys(recipientStates[page].states);

/** The state asked for, or the first one of the page. */
export function recipientState(page: PageId, wanted: unknown): string {
  const names = stateNames(page);
  return names.find((name) => name === wanted) ?? names[0] ?? "";
}

export const RECIPIENT_DEMO_PATH = "/demo/my-parcel";
