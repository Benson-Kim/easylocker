# Cases: design

A buyer without an account says that something is wrong with a parcel. They have a number at once, a person reads it by a day and hour we name, and they hear what happens next. Our honest limit: we do not hold the money for the goods.

## Who does what

| | Needs | Because |
|---|---|---|
| Send a report, send photos | Number and digits | Somebody who gets no SMS has to be able to say so |
| See its number | The browser that sent it, or the phone | |
| Read it, add to it, agree, disagree, let the seller see it | The phone | The seller, the shop and the rider know the number and the digits too |
| Read it as support | `cases.read`, written down each time | Private words |
| Ask and answer | `cases.answer`. After "I do not agree" only who has not answered yet | A way up |
| Learn of it as the seller | An own parcel, and a kind that is theirs to answer | |
| Read it as the seller | The buyer's yes, which can be taken back | |

`proved_by` tells support whether the sender held the phone. A report starts no payment and moves no parcel.

## What it joins

`app/partners/cases.py` does it in the transaction of the case: the task `buyer_report` in custody (so taking, handing on and counting tasks work as for every other), the messages, and the seller. `AroundCases.opened` is also the place where a claim starts, once claims are here: a buyer's report about the goods is told to it with the side of the buyer, because only the seller is paid.

## Photos

They come one by one before the report that names them, so that the one request whose answer matters is small. A photo that no report names within an hour is deleted. They lie in the database: a report and its photos are there together or not at all, and deleting is one statement. In backups they live as long as those. When there are too many, another adapter behind `Photos` puts them elsewhere.

`domain/picture.py` checks each file by what it is and builds it anew. It decodes PNG as far as the size of what is drawn, and JPEG and WebP by their structure, because no library for pictures is part of the server. What is inside the drawn data of a JPEG is not looked at. Photos leave the server only as base64 in JSON, so no browser opens one as a page.

## The answer that is lost

`POST /my-parcel/sendings` says what became of a report or an addition: `done`, or `never`, which takes the key so that a late arrival is refused.

## Left for later

- Claims start from here (see above).
- Reports that sellers open, and support for somebody who calls.
- What people wrote has no end of its own yet, only their photos.
