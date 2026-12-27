import { m } from "../message";

export const payment = {
  whatNext: m("What happens next", "Kinachofuata"),
  "pay.title": m("Pay on delivery", "Lipa ukipokea"),
  "pay.keep": m("Keep the parcel", "Baki na kifurushi"),
  "pay.before": m("Before the code", "Kabla ya msimbo"),
  "pay.notYet": m("Do not let them pay yet", "Wasilipe bado"),
  "pay.notYet.line": m(
    "No network. The seller’s answer cannot reach this phone.",
    "Hakuna mtandao. Jibu la muuzaji haliwezi kufika kwenye simu hii.",
  ),
  "pay.notYet.say": m(
    "Please do not pay yet. My phone has no network. If you pay now, I cannot give you the parcel.",
    "Tafadhali usilipe bado. Simu yangu haina mtandao. Ukilipa sasa, siwezi kukupa kifurushi.",
  ),
  "pay.tillLater": m(
    "The till number shows here when there is network.",
    "Namba ya till itaonekana hapa mtandao ukirudi.",
  ),
  "pay.untold.line": m(
    "Our system did not say whom they pay.",
    "Mfumo wetu haukusema wamlipe nani.",
  ),
  "pay.untold.say": m(
    "Please do not pay yet. I cannot see where the money goes. I am asking again.",
    "Tafadhali usilipe bado. Sioni pesa inaenda wapi. Nauliza tena.",
  ),
  "pay.untold.more": m(
    "Perhaps somebody said already that it is paid. Then only the seller can confirm it.",
    "Labda mtu alishasema kuwa imelipwa. Basi ni muuzaji tu anayeweza kuthibitisha.",
  ),
  "pay.askWhom": m("Ask again", "Uliza tena"),
  "pay.lookAgain": m("Look for network again", "Tafuta mtandao tena"),
  "pay.goKeep": m("Go, and keep the parcel", "Ondoka, baki na kifurushi"),
  "pay.already": m("They have paid already", "Wameshalipa"),
  "pay.till": m("Pay to the seller’s till", "Lipa kwa till ya muuzaji"),
  "pay.pochi": m("Pay to the seller’s Pochi la Biashara", "Lipa kwa Pochi la Biashara ya muuzaji"),
  "pay.say.pochi": m(
    "Please open our SMS. The Pochi number in the SMS and the number here must be the same. Then pay {amount}.",
    "Tafadhali fungua SMS yetu. Namba ya Pochi iliyo kwenye SMS na iliyo hapa lazima zifanane. Kisha lipa {amount}.",
  ),
  "pay.amount": m("Amount", "Kiasi"),
  "pay.name": m("Name shown", "Jina linaloonekana"),
  "pay.say": m(
    "Please open our SMS. The till in the SMS and the till here must be the same. Then pay {amount}.",
    "Tafadhali fungua SMS yetu. Till iliyo kwenye SMS na iliyo hapa lazima zifanane. Kisha lipa {amount}.",
  ),
  "pay.noCash": m("Do not take cash", "Usichukue pesa taslimu"),
  "pay.noCash.line": m(
    "Not even to help. The buyer pays the seller from their own phone.",
    "Hata kusaidia. Mnunuzi humlipa muuzaji kutoka simu yake mwenyewe.",
  ),
  "pay.saysPaid": m("The buyer says they have paid", "Mnunuzi anasema amelipa"),
  "pay.notSame": m("Not the same", "Hazifanani"),
  "pay.willNot": m("Will not pay", "Hatalipa"),
  "till.stop": m("Do not pay to this till", "Usilipe kwa till hii"),
  "till.stop.line": m(
    "The SMS and this phone say different things.",
    "SMS na simu hii zinasema tofauti.",
  ),
  "till.say": m(
    "Please do not pay. The numbers are not the same. We ask our support first.",
    "Tafadhali usilipe. Namba hazifanani. Tunauliza huduma yetu kwanza.",
  ),
  "pay.tag": m("The buyer says paid", "Mnunuzi anasema amelipa"),
  "pay.since": m("Since the buyer said so, at {time}", "Tangu mnunuzi aseme hivyo, saa {time}"),
  "pay.waiting": m("The seller has not confirmed yet", "Muuzaji hajathibitisha bado"),
  "pay.waiting.line": m(
    "Keep the parcel until they do. After 15 minutes you may go.",
    "Baki na kifurushi hadi athibitishe. Baada ya dakika 15 unaweza kuondoka.",
  ),
  "pay.waiting.say": m(
    "Thank you. The seller is checking their till now. I give you the parcel as soon as they confirm.",
    "Asante. Muuzaji anaangalia till yake sasa. Nitakupa kifurushi mara tu atakapothibitisha.",
  ),
  "pay.long": m("You may go now, or wait", "Unaweza kuondoka sasa, au kusubiri"),
  "pay.long.line": m(
    "No answer from the seller. You did your part. The payment is between the buyer and the seller.",
    "Hakuna jibu kutoka kwa muuzaji. Umefanya sehemu yako. Malipo ni kati ya mnunuzi na muuzaji.",
  ),
  "pay.long.say": m(
    "The seller has not answered. I must keep the parcel. It is safe. Support will help you with the seller.",
    "Muuzaji hajajibu. Lazima nibaki na kifurushi. Kiko salama. Huduma itakusaidia na muuzaji.",
  ),
  "pay.notProof": m("A message on their phone is not proof", "Ujumbe kwenye simu yao si ushahidi"),
  "pay.notProof.line": m(
    "Do not check it or judge it. Only the seller can confirm.",
    "Usiukague wala kuuamua. Muuzaji pekee anaweza kuthibitisha.",
  ),
  "pay.mustGo": m("I must go now, I keep the parcel", "Lazima niende, ninabaki nacho"),
  "pay.askAgain": m("Look for the answer again", "Tafuta jibu tena"),
  "pay.noAnswerHere": m("No answer can reach you here", "Hakuna jibu linaloweza kukufikia hapa"),
  "pay.noAnswerHere.line": m(
    "What the buyer said is saved. The seller is asked when this phone has network.",
    "Alichosema mnunuzi kimehifadhiwa. Muuzaji ataulizwa simu hii ikipata mtandao.",
  ),
  "pay.notSeen": m("The seller has not seen the money", "Muuzaji hajaona pesa"),
  "pay.notSeen.say": m(
    "The seller says the money is not in the till. Please check the till number and the name in your M-Pesa message, and call the seller.",
    "Muuzaji anasema pesa haziko kwenye till. Tafadhali angalia namba ya till na jina kwenye ujumbe wako wa M-Pesa, na umpigie muuzaji.",
  ),
  "pay.often": m("Often it is one of these", "Mara nyingi ni mojawapo ya haya"),
  "pay.often.1": m("Another till number was typed", "Namba nyingine ya till iliandikwa"),
  "pay.often.2": m(
    "The message is old, or was sent on by someone",
    "Ujumbe ni wa zamani, au ulitumwa na mtu mwingine",
  ),
  "pay.often.3": m("M-Pesa is slow", "M-Pesa ni polepole"),
  "pay.confirmed": m("The seller has the money", "Muuzaji amepata pesa"),
  "pay.letGo": m("Give it without payment", "Kitoe bila malipo"),
  "pay.answered": m("The seller says you may hand over", "Muuzaji anasema unaweza kukabidhi"),
  "pay.toDigits": m("Next: they type the digits", "Kisha: waandike tarakimu"),
  "pay.nowDigits": m(
    "Now the buyer types the last 4 digits and the code, as always.",
    "Sasa mnunuzi aandike tarakimu 4 za mwisho na msimbo, kama kawaida.",
  ),
  "pay.nowCode": m(
    "Now scan the parcel. Then the buyer types the last 4 digits and the code, as always.",
    "Sasa skani kifurushi. Kisha mnunuzi aandike tarakimu 4 za mwisho na msimbo, kama kawaida.",
  ),
  "pay.left": m("You keep the parcel", "Unabaki na kifurushi"),
  "pay.left.1": m(
    "The seller is asked when your record is sent.",
    "Muuzaji ataulizwa rekodi yako ikitumwa.",
  ),
  "pay.left.2": m(
    "Your visit cannot be sent as a record yet. Tell support that you left.",
    "Ziara yako haiwezi kutumwa kama rekodi bado. Iambie huduma kwamba uliondoka.",
  ),
  "pay.left.line": m(
    "Never paid, never delivered: the record says “the buyer says paid”.",
    "Si imelipwa, si kimefika: rekodi inasema “mnunuzi anasema amelipa”.",
  ),
  "willNot.what": m("What does the buyer say?", "Mnunuzi anasema nini?"),
  "willNot.noMoney": m("“I have no money now”", "“Sina pesa sasa”"),
  "willNot.noMoney.line": m("Go, and keep the parcel", "Ondoka, baki na kifurushi"),
  "willNot.refuses": m("“It costs too much” or “I do not want it”", "“Ni ghali mno” au “Sikitaki”"),
  "willNot.refuses.line": m("Record: they do not want it", "Rekodi: hawakitaki"),
  "willNot.thought": m("“I thought it was paid”", "“Nilidhani imelipwa”"),
  "willNot.thought.line": m("We ask the seller. You wait", "Tunamuuliza muuzaji. Unasubiri"),
  "willNot.stays": m("The parcel stays with you.", "Kifurushi kinabaki nawe."),
} as const;
