# 03 — Science and expert knowledge on parcel lockers and out-of-home delivery

Research date: 2026-12-24 (two rounds). Web research only. All URLs accessed on that date.

## Revision 2 — changelog

Made after review by the planning session.

**Corrections to Revision 1 (do not reuse the old numbers)**
- **Seattle dwell is not a public-locker law.** The building locker (median 4.2 h) is far faster than public networks (22–48% still uncollected at 24 h in the Swipbox/PostNord data). The default for the simulation changes (section 3).
- **Sailer et al.:** 13.7% / 12.6% are arXiv-version figures. The journal abstract reports 3.4% / 2.8% and adds overbooking.
- **Akkerman et al.:** "19.9 points below no out-of-home" was wrong. Their Table 3 gives 20.8% saving against home-only; 19.9 is the gap to another policy (PPO).
- **The "Leung 2023" Australia Post study exists** (J. Transport Geography 110:103634). It reports means, not quantiles.
- **Lyu and Teo** was read through an open repository copy, adding a Singapore dwell point.
- Evidence tags were redone; title-only entries no longer carry a finding.

**Added:** 17 deep reads; a public-network dwell table; refits with an uncollected-share table; hour and weekday curves; "Where the simulation disagrees with the literature"; 26 dated expert and industry items; a new access note.

## Evidence tags

- **[V]** the claim was seen in the source text: read directly, or quoted by a reading pass whose quoted string I matched by script against the saved text. A matched string shows the words are in the source, not that every surrounding interpretation is right.
- **[C]** read off a chart or figure by eye; approximate.
- **[D]** reported by a first-round reading agent as seen in the page; not re-checked against saved text.
- **[A]** abstract only.
- **[S]** search snippet, model summary, press or secondary source.
- **[T]** bibliographic record only (title, authors, venue). No finding is claimed.
- **[I]** my inference or computation.

The saved source texts sit in session scratch storage, not in the repository.

## 1. Bibliography (re-tagged)

One line per work: citation and identifier, then finding and tag. **[T] means no finding is claimed.**


### A. Location and network design

- **[B1]** Deutsch Y., Golany B. (2018; online 2017). *A parcel locker network as a solution to the logistics last mile problem.* Int. J. Production Research. DOI 10.1080/00207543.2017.1395490. — [T]
- **[B2]** Faugère L., Montreuil B. (2020). *Smart locker bank design optimization for urban omnichannel logistics: assessing monolithic vs modular configurations.* Computers & Industrial Engineering. DOI 10.1016/j.cie.2018.11.054. — A related 2017 slide deck describes scenario mixes by parcel size; results not seen [S].
- **[B3]** Kahr M. (2022). *Determining locations and layouts for parcel lockers to support supply chain viability.* Omega. DOI 10.1016/j.omega.2022.102721. — Joint siting and layout; prefers small and medium compartments over large in its artificial and Austrian case study [V]. Deep read D12.
- **[B4]** Raviv T., Gansterer M. (2026). *Location, capacity, and layout problems of automated parcel lockers.* Encyclopedia of Operations Management. DOI 10.1016/b978-0-443-28993-4.00092-5. — [T]
- **[B5]** Lyu G., Teo C.-P. (2022). *Last mile innovation: the case of the Locker Alliance Network.* Manufacturing & Service Operations Management 24(5):2425–2443. https://ideas.repec.org/a/inm/ormsom/v24y2022i5p2425-2443.html (working paper SSRN 3471166). — Singapore: median retrieval 7.49 / 6.36 / 6.97 h over three months, about 3/4 within 24 h; 250 m coverage recommended [V]. Deep read D7.
- **[B6]** Kurowski M., Sobolewski M., Koszorek M. (2023). *Geometrical parcel locker network design with consideration of users' preferences.* Sustainability 15(20):15114. DOI 10.3390/su152015114. — Median declared maximum walk 500 m [D, abstract wording]; quartiles and coverage radii came from a page summary [S]. A second attempt returned 403.
- **[B7]** Iwan S., Kijewska K., Lemke J. (2016). *Analysis of parcel lockers' efficiency as the last mile delivery solution.* Transportation Research Procedia. DOI 10.1016/j.trpro.2016.02.018. — [T]
- **[B8]** Schwerdfeger S., Boysen N. (2020). *Optimizing the changing locations of mobile parcel lockers in last-mile distribution.* EJOR 285(3):1077–1094. DOI 10.1016/j.ejor.2020.02.033. — Minimises a mobile-locker fleet so each customer is in range at some time [S].
- **[B9]** Schwerdfeger S., Boysen N. (2022). *Who moves the locker? A benchmark study of alternative mobile parcel locker concepts.* SSRN. DOI 10.2139/ssrn.4063099. — Benchmarks mobile-locker concepts [S].
- **[B10]** Kötschau, Soeffker, Ehmke (2023). *Mobile parcel lockers with individual customer service.* Networks. DOI 10.1002/net.22173. — 12–17% more customers served is a search-summary figure; its attribution to this paper is uncertain [S, I]. Not obtained.
- **[B11]** Peppel M., Spinler S., Winkenbach M. (2024). *Integrating mobile parcel lockers into last-mile delivery networks: an operational design.* Int. J. Physical Distribution & Logistics Mgmt. DOI 10.1108/ijpdlm-01-2023-0055. — [T]
- **[B12]** Hedayati S., Setak M., van Woensel T., Demir E. (2023). *Re-supplying autonomous mobile parcel lockers in last-mile distribution.* SSRN. DOI 10.2139/ssrn.4572060. — [T]
- **[B13]** Liu, Jacquillat, Wang, Zhao (2026). *Optimizing mobile parcel locker operations using learning-augmented column generation.* SSRN. DOI 10.2139/ssrn.6324039. [I from title]. — [T]
- **[B14]** Rodriguez Esparza (2024). *Optimizing parcel locker locations under capacity and pick-up time constraints.* SSRN. DOI 10.2139/ssrn.4840049. [I from title]. Relevance: pickup time in location models. — [T]
- **[B15]** Liu, Malhotra, Hassini (2026). *A parcel locker sharing system to enhance accessibility and equity.* J. Transport Geography. DOI 10.1016/j.jtrangeo.2025.104504. [I from title]. Relevance: equity and shared lockers. — [T]
- **[B16]** Batmaz, Güvenç Pelit, Erişkan, Soysal (2026). *Multi-period mobile parcel locker location-allocation with heterogeneous…* OPSEARCH. DOI 10.1007/s12597-025-01056-z. (title truncated in record). [I]. — [T]
- **[B17]** Bovkir R., Moslem S., Pilla F. (2025). *GIS-based fuzzy MCDM for selecting optimal parcel locker locations.* Land Use Policy. DOI 10.1016/j.landusepol.2025.107771. [I from title]. Relevance: GIS siting. — [T]
- **[B18]** Chega G. (2023). University of Cape Town thesis on accessibility/coverage of pickup points in Gauteng. https://open.uct.ac.za/bitstreams/c30f7ffb-5ef1-4251-8cf2-7b2355d50e9e/download. — Coverage modelling of Gauteng pickup points [S].

### B. Capacity, dwell, admission

- **[B19]** Sailer D., Klein R., Steinhardt C. (2024 arXiv; Transportation Science 2026). *Dynamic demand management for parcel lockers.* DOI 10.1287/trsc.2024.0871; arXiv 2409.05061. — Deep read D1. Journal abstract: +3.4% over myopic, +2.8% over an industry policy, with overbooking [A]. arXiv v2: +13.7% / +12.6% [V]. Journal DOI 10.1287/trsc.2024.0871 (2026).
- **[B20]** Mancini S., Gansterer M. (2025/26). *Dynamic stochastic parcel locker assignment with uncertain pick-up times.* Omega. DOI 10.1016/j.omega.2025.103478. — Accept/reject then assign, with uncertain pickup; abstract only, publisher and repository returned 403 [A].
- **[B21]** Sethuraman S., Bansal A., Mardan S., Resende M.G.C., Jacobs T.L. (2024). *Amazon Locker capacity management.* INFORMS J. Applied Analytics; arXiv 2312.06579 (11 Dec 2023); DOI 10.1287/inte.2023.0005. — Deep read D2 [V].
- **[B22]** Ranjbari A., Diehl C., Dalla Chiara G., Goodchild A. (2022). *What is the right size for a residential building parcel locker?* Transportation Research Record. DOI 10.1177/03611981221123807. — Method for right-sizing a building locker; the Urban Freight Lab summary gives 15–35% average occupancy, 51% December peak [V].
- **[B23]** Diehl C. (2021). *Examining the effects of common carrier lockers on residential delivery.* MUP thesis, Univ. of Washington. https://digital.lib.washington.edu/researchworks/bitstreams/6180bf22-af92-4439-84cc-a05bcb303eb3/download. — Deep read D15 [V].
- **[B24]** Ranjbari A., Diehl C., Dalla Chiara G., Goodchild A. (2023). *Do parcel lockers reduce delivery times? Evidence from the field.* Transportation Research Part E 172:103070. DOI 10.1016/j.tre.2023.103070. — Courier time in building fell significantly; curb dwell change insignificant [D].
- **[B25]** Suárez C.A., Deza A., Raviv T. (2026). *Admission and assortment optimization for multi-size automated parcel lockers.* arXiv 2607.01489. — Deep read D3 [V].
- **[B26]** Zhou Z., Kulcsar B. (2026). *No room at the parcel locker? Multi-period vehicle routing with stochastic pickup times.* arXiv 2612.14527. — Deep read D4 [V].
- **[B27]** Akkerman F., Dieter P., Mes M. (2024). *Learning dynamic selection and pricing of out-of-home deliveries.* Transportation Science. DOI 10.1287/trsc.2023.0434; arXiv 2311.13983. — Deep read D6. 20.8% saving vs home-only on the Seattle case; lockers never fill there [V].
- **[B28]** Matijašević et al. (2026). *Simulation analysis of parcel locker system performance under different levels of customer…* SYM-OP-IS 2026. DOI 10.37528/ftte/9788673955254/symopis.2026.en.52. (title truncated). [I]. — [T]
- **[B29]** Nguyen (n.d.). *Learning techniques for the load forecasting of parcel pick-up points.* DOI 10.70675/8d73c75fz17d2z434bz8d01z3252b204b71f. (record lacks year). [I from title]. — [T]

### C. Routing

- **[B31]** Reyes D., Savelsbergh M., Toriello A. (2017). *Vehicle routing with roaming delivery locations.* Transportation Research Part C. DOI 10.1016/j.trc.2017.04.003. — [T]
- **[B32]** Özbaygın G., Karaşan O., Savelsbergh M., Yaman H. (2017). *A branch-and-price algorithm for the VRP with roaming delivery locations.* Transportation Research Part B. DOI 10.1016/j.trb.2017.02.003. [I]. — [T]
- **[B33]** Özbaygın G., Savelsbergh M. (2019). *An iterative re-optimization framework for the dynamic VRP with roaming delivery locations.* Transportation Research Part B. DOI 10.1016/j.trb.2019.08.004. [I]. — [T]
- **[B34]** Dumez D., Lehuédé F., Péton O. (2021). *A large neighborhood search approach to the vehicle routing problem with delivery options.* Transportation Research Part B 144:103–132. DOI 10.1016/j.trb.2020.11.012. — Customers rank delivery options; LNS with set partitioning [S]. HAL refused; see Tilk et al. (D9) for the same problem family.
- **[B35]** Enthoven D., Jargalsaikhan B., Roodbergen K., uit het Broek M. (2020). *The two-echelon VRP with covering options: city logistics with cargo bikes and parcel lockers.* Computers & Operations Research. DOI 10.1016/j.cor.2020.104919. — [T]
- **[B36]** Ulmer M., Streng S. (2019). *Same-day delivery with pickup stations and autonomous vehicles.* Computers & Operations Research. DOI 10.1016/j.cor.2019.03.017. [I]. — [T]
- **[B37]** Moradi, Mafakheri, Wang (2026). *Two-echelon electric VRP with mobile parcel lockers: a three-stage adaptive…* Computers & Operations Research. DOI 10.1016/j.cor.2026.107706. [I]. — [T]
- **[B38]** Maleki M., Rayburg S., Glackin S. (2025). *Demographic and operational factors in public-transport-based parcel locker crowdshipping.* Logistics 9(2):55. DOI 10.3390/logistics9020055. — Stated preference for lockers within 1 km; pay distribution for crowd carriers [D].
- **[B39]** Mercurio, Schlicher, Rohmer, Van Woensel (2026). *Collaboration in parcel locker networks: a cooperative game for the joint placement of lockers.* Int. J. Production Economics. DOI 10.1016/j.ijpe.2026.110096 — [T]
- **[B40]** Lim S.F.W.T., Wang X., Webster S. (2023). Failed-delivery-aware routing. Production and Operations Management 32(4):1262–1284. https://ideas.repec.org/a/bla/popmgt/v32y2023i4p1262-1284.html. — "Up to 20%" first-attempt failures and ~10% reduction by routing [S].

### D. Adoption and behaviour

- **[B41]** Vakulenko Y., Hellström D., Hjort K. (2018). *What's in the parcel locker? Exploring customer value in e-commerce last mile delivery.* J. Business Research. DOI 10.1016/j.jbusres.2017.11.033. [I]. — [T]
- **[B42]** Yuen K.F., Wang X., Ma F., Wong Y.D. (2019). *The determinants of customers' intention to use smart lockers for last-mile deliveries.* J. Retailing and Consumer Services. DOI 10.1016/j.jretconser.2019.03.022. [I]. — [T]
- **[B43]** Wang X., Yuen K.F., Wong Y.D., Teo C.C. (2018). *An innovation diffusion perspective of e-consumers' initial adoption of self-collection service.* Int. J. Logistics Management. DOI 10.1108/ijlm-12-2016-0302. [I]. — [T]
- **[B44]** Jang, Hong, Lee (2024). *Exploring the behavioral adoption of automated parcel locker systems under COVID-19.* Transport Policy. DOI 10.1016/j.tranpol.2024.03.016. [I]. — [T]
- **[B45]** Tsai, Ngo, Che (2024). *Last-mile delivery during COVID-19: a systematic review of parcel locker adoption and consumer…* Acta Psychologica. DOI 10.1016/j.actpsy.2024.104462. [I]. Relevance: review of adoption factors. — [T]
- **[B46]** Gruber J., Heldt B., Seidel S. (2023). *New neighborhood, old habits? Delivery preferences of residents in new development areas (Berlin).* J. Shipping and Trade 8(1):7. DOI 10.1186/s41072-023-00138-9. — 80% prefer doorstep delivery [D]; 7–13% prefer lockers, mean willingness to pay €0.59 [S].
- **[B47]** Iannaccone G., Marcucci E., Gatta V. (2021). *What young e-consumers want? Forecasting parcel lockers choice in Rome.* Logistics 5(3):57. DOI 10.3390/logistics5030057. — Distance and accessibility dominate locker choice; 282 respondents [D].
- **[B48]** Simović S., Ivanišević T., Trifunović A. (2026). *Analysis of user attitudes and behavior… traditional delivery and parcel lockers.* Logistics 10(4):90. DOI 10.3390/logistics10040090. — 8.6% collect from lockers vs 67.1% at home, n=420 [D].
- **[B49]** Asdecker B. (2021). *Building the e-commerce supply chain of the future: consumer acceptance of alternative places of delivery.* Logistics 5(4):90. DOI 10.3390/logistics5040090. — One interviewee raised limited mobility [D].
- **[B50]** Toparkus & Kapser (2026). *Consumer acceptance of parcel lockers as an alternative last-mile delivery solution.* SSRN. DOI 10.2139/ssrn.6993252. [I]. — [T]
- **[B51]** Alamoudi & Salam (2026). *Optimizing last-mile delivery solutions: user behavioral intention…* Logistics 10(8):173. DOI 10.3390/logistics10080173. [I]. — [T]
- **[B52]** Lee & Endar (2026). *Moderating effect of trust on key factors influencing customer acceptance of parcel lockers.* Research Square preprint. DOI 10.21203/rs.3.rs-9246837/v1. [I]. Preprint, not peer reviewed. — [T]
- **[B53]** Pitney Bowes / Morning Consult consumer survey (US). Reported in Parcel and Postal Technology International: https://www.parcelandpostaltechnologyinternational.com/news/parcels/more-than-half-of-americans-worry-about-doorstep-parcel-theft.html. — 53% fear doorstep theft; 30% would pay more for a locker [S, vendor-commissioned].

### E. Environment, cost, failed delivery

- **[B54]** Schnieder M., Hinde C., West A. (2021). *Sensitivity analysis of emission models of parcel lockers vs home delivery based on HBEFA.* Int. J. Environmental Research and Public Health 18(12):6325. DOI 10.3390/ijerph18126325. — Customer driving nearly erases van savings [S].
- **[B55]** Giuffrida et al. (simulation), cited in the review above. — 0.299 vs 0.102 kg CO2e per parcel, customer trips excluded; original not retrieved [S].
- **[B56]** Saggu (2023). TU Delft MSc thesis, *Analyzing the environmental effects of the Parcel Locker System.* https://repository.tudelft.nl/record/uuid:deb9e8bf-5713-40d7-9724-07065f28efc4. — 42 g (urban, walking) to 1,028 g (rural, driving) CO2e per parcel [S].
- **[B57]** Buijs P., Niemeijer R. (2022). *A greener last mile: reviewing the carbon emission impact of pickup points in last-mile parcel delivery.* SSRN. DOI 10.2139/ssrn.4169737. [I from title]. — [T]
- **[B58]** Seghezzi A., Siragusa C., Mangiaracina R. (2022). *Parcel lockers vs home delivery: a model to compare last-mile delivery cost in urban and rural areas.* IJPDLM. DOI 10.1108/ijpdlm-03-2020-0072. — [T]
- **[B59]** Loqate (Dec 2020 survey of 304 retail executives), *Fixing failed deliveries*, as summarised via search. — 8% failed deliveries; US$17.20 / £11.6 per failure [S, survey of retail executives].

### F. Open networks and policy

- **[B60]** Montreuil B. (2011). *Toward a Physical Internet: meeting the global logistics sustainability grand challenge.* Logistics Research. DOI 10.1007/s12159-011-0045-x. — Physical-internet founding paper; blocked [T].
- **[B61]** ERGP (June 2024). Report on access to parcel delivery infrastructure. — Deep read D16: read in full [V].
- **[B62]** WIK-Consult (2024). *Diskussionsbeitrag zu anbieterneutralen Paketstationen*, No. 505. https://www.wik.org/en/publications/publication/diskussionsbeitrag-zu-anbieterneutralen-paketstationen-nr-505. — Deep read D17: read in full [V]. Author Sonja Thiele, December 2023.
- **[B63]** ISO/AWI 25414-1 (in development). https://www.iso.org/standard/94169.html. — Interoperability standard under development [S].

### G. Security and accessibility

- **[B64]** Staat P., Jansen K., Zenger C., Elders-Boll H., Paar C. (2022). WiSec '22. arXiv:2202.06554. — Relay attack over 90 m on a car and a smart lock [D].
- **[B65]** Kerrison S. (2022). *IoT Droplocks: wireless fingerprint theft using hacked smart locks.* arXiv:2208.13343 (DOI 10.1109/iThings-GreenCom-CPSCom-SmartData-Cybermatics55523.2022.00054). — Modified smart locks can harvest fingerprints [D].
- **[B66]** Kerrison S. (2024). *Fingerprint theft using smart padlocks: droplock exploits and defenses.* arXiv:2407.21398. [V]. — Extends the above with controls [D].
- **[B67]** Allen A., Mylonas A., Vidalis S. (2023). Technical report on CVEs in smart locks. arXiv:2312.00021. — Three smart-lock CVEs [D].
- **[B68]** Vattheuer C., Liu C., Abedi A., Abari O. (2023). *Are home security systems reliable?* arXiv:2301.07202. — Z-Wave attacks from 100 m [D].
- **[B69]** Rieger P. et al. (2023). *ARGUS: context-based detection of stealthy IoT infiltration attacks.* arXiv:2302.07589. — Context-based detection, F1 ≥ 99.64% in smart homes, not lockers [D].
- **[B70]** Bapat C. et al. (2017). *Smart-lock security re-engineered using cryptography and steganography.* SSCC'17, CCIS 746. DOI 10.1007/978-981-10-6898-0_27; arXiv:1901.06381. — BLE man-in-the-middle analysis [D].
- **[B71]** Guan Z., Xiong Z., Fan M. (2024). *FetchAid: making parcel lockers more accessible to blind and low-vision people.* CHI '24. arXiv:2402.15723. — 12 blind/low-vision participants helped by a vision app [D].
- **[B72]** U.S. Access Board (2010). ADA Standards, §225.2.1 and §308. https://www.access-board.gov/ada/. — At least 5% of lockers accessible [D]; 15–48 in reach range came from a page summary [S].

### H. Beyond parcels

- **[B73]** Thungula F.L., Mathews V. (2026). *ART patients' experiences of using Pelebox smart lockers for medication collection.* AIDS Care. DOI 10.1080/09540121.2026.2765141. — Medication lockers, rural South Africa, 28 adults; PIN delays and language limits [D].
- **[B74]** Jayagobi P.A. et al. (2026). *The contactless milk depot…* J. Human Lactation. DOI 10.1177/08903344261475018. — Freezer-locker milk depot with temperature alerts [D, abstract].
- **[B75]** Hernández-Sánchez D. et al. (2026). *Implementing semi-automated medication dispensing for people with HIV.* Healthcare 14(4):429. DOI 10.3390/healthcare14040429. [R; PubMed metadata only]. — [T]

### I. Emerging markets and forecasts

- **[B76]** *The last mile delivery problem: a Kenyan retail perspective* (2022), Acta Logistica; https://pure.uj.ac.za/en/publications/the-last-mile-delivery-problem-a-kenyan-retail-perspective/. — Weak addressing is the top last-mile problem for seven Nairobi retailers [S].
- **[B77]** Nairobi customer survey, J. Transport and Supply Chain Management (Feb 2023), https://doaj.org/article/4ead9a00191f4bdab4cdb95ceb974982. — Nairobi, n=467 satisfaction survey [S].
- **[B78]** *A comparative analysis of last mile delivery in Kenya's online retail subsector*, Retail and Marketing Review (June 2024), https://zenodo.org/records/11612249. — Kenya retail survey: attended delivery, same-day, phone tracking valued [S].
- **[B79]** Pick-Up Mtaani (Safaricom/Vodafone feature, 23 Apr 2021). https://www.vodafone.com/news/digital-society/pick-up-mtaani. — Shop pickup points with M-PESA and SMS code [S, company].
- **[B80]** Jumia Kenya rural e-commerce report (2025/26). https://group.jumia.com/download/files/community/articles/jumia-kenyas-2nd-rural-e-commerce-report-expanding-access-driving-inclusion-connection-border-to-border-1771847915.pdf. — 60% of Jumia Kenya orders from outside main cities [S, company].
- **[B81]** Pitney Bowes Parcel Shipping Index (2025 data). https://www.pitneybowes.com/us/shipping-index.html. — US 23.1bn parcels in 2025, 31bn forecast for 2031 [D].
- **[B82]** UPU (9 Oct 2026). *The State of the Postal Sector 2026.* https://www.upu.int/en/publications/2ipd/the-state-of-the-postal-sector-2026-orchestrating-a-postal-future. — Posts capture a limited share of parcel growth; no locker numbers [D].
- **[B83]** Grand View Research, Europe smart parcel locker market. https://www.grandviewresearch.com/horizon/outlook/smart-parcel-locker-market/europe. — Europe smart-locker market US$295.8m (2024) [S].
- **[B84]** Cross-Border Magazine (2025). *Parcel lockers in Europe 2025.* https://cross-border-magazine.com/parcel-lockers-in-europe-2025/. — Germany 30,000 Packstations target by 2030 [S].

### J. Added in Revision 2

- **[B85]** Leung A., Lachapelle U., Burke M. (2023). Australia Post locker pickup records. J. Transport Geography 110:103634. https://research-repository.griffith.edu.au/server/api/core/bitstreams/5552cade-7c03-4aea-80e0-6c6cef9a1835/content — 867,914 pickups, 51 lockers; mean about 15–16 h [V]. Deep read D13.
- **[B86]** TØI (Norwegian Institute of Transport Economics), report 1959/2023 on parcel lockers. https://www.toi.no/getfile.php/1329220-1797107119/Rappark/Report/2023/1959-2023/1959-2023_elektronisk.pdf — public dwell quantiles [V]. Deep read D14.
- **[B87]** TØI report 1901/2022, locker pilot summary. https://www.toi.no/getfile.php/1373525-1658913067/Publikasjoner/T%C3%98I%20rapporter/2022/1901-2022/1901-2022_Summary.pdf — mean 1.5 days [V].
- **[B88]** Sailer D., Klein R., Steinhardt C. (2026). *Demand management for probabilistic service options.* arXiv 2610.21351 (preprint) [V]. Deep read D5.
- **[B89]** Grabenschweiger J., Doerner K., Hartl R., Savelsbergh M. (2021). VRP with heterogeneous locker boxes. https://link.springer.com/content/pdf/10.1007/s10100-020-00725-2.pdf [V]. Deep read D8.
- **[B90]** Tilk C., Olkis K., Irnich S. (2021). The last-mile VRP with delivery options. https://link.springer.com/content/pdf/10.1007/s00291-021-00633-0.pdf [V]. Deep read D9.
- **[B91]** Boysen N., Fedtke S., Schwerdfeger S. (2021). Last-mile delivery concepts: a survey. https://link.springer.com/content/pdf/10.1007/s00291-020-00607-8.pdf [V]. Deep read D10.
- **[B92]** Liu et al. Route planning for mobile parcel lockers (hybrid Q-learning). arXiv 2209.04265 [V]. Deep read D11.
- **[B93]** Miedema (2025). DHL eCommerce NL locker utilisation, master's thesis, Univ. of Twente. https://essay.utwente.nl/fileshare/file/107197/Miedema_MA_BMS.pdf — right-skewed load; most numbers redacted [V].
- **[B94]** Matkahuolto (2026). Filling rate and redirection of parcels (operator page) — monthly locker redirect shares [V]. Section 6.2.
- **[B95]** MLIT Japan (2026). Redelivery rate survey. https://www.mlit.go.jp/report/press/content/002010908.pdf — 7.6% in April 2026 [V].
- **[B96]** Raviv T., Gansterer M., chapter author copy, https://tal69.github.io/assets/pdf/f40624_4e176d0c0a704e408015be67ff0d569d.pdf (text of B4) — pooling lowers rejection sharply [V].

Count: 83 from Revision 1 plus 12 added = 95 works. Industry items are in section 8.


---

## 2. Deep reads

Format: model; data; result; holds when; breaks if. All [V] unless marked.

### Capacity, admission, reservation

**D1. Sailer, Klein, Steinhardt, dynamic demand management (B19).**
*Model:* one locker, three sizes with upgrading, one delivery a day. Accept or reject at order time only if a compartment can be guaranteed on the delivery day; physical assignment at a daily cut-off; learned value function with rollout.
*Data:* synthetic. 15/10/5 compartments, maximum storage 3 days, pickup on day 1/2/3 of 0.6/0.2/0.2 (plus faster "premium" variants), premium lead time 1 day, standard 1–5 days.
*Result:* arXiv v2: +10.8% (13.7% with rollout) over accept-if-feasible and 12.6% over an industry-style policy; accept/reject matters more than allocation. Journal abstract [A]: +3.4% and +2.8%, with overbooking.
*Holds when:* classes differ in value or dwell and the dwell law is known; commitment at order time.
*Breaks if:* classes are identical (small gain), customers substitute between lockers, couriers miss the daily run, or expired parcels are not removed on time [I for the last two].

**D2. Sethuraman et al., Amazon Locker capacity management (B21).**
*Model:* random forests forecast 7-day demand and dwell probability; a linear programme reserves capacity by ship option; orders are tested at order time against predicted occupancy on the delivery day.
*Data:* production; simulation on 30 US lockers. Dwell support 0–6 days; pickup advised within 3 days, carrier retrieves within a further 2–3 days.
*Result:* 2017: 20% of locker requests rejected, 18–35% of those unjustified. Simulation throughput +6% average, +23% maximum; +9% year on year in the 2018 holiday season. Demand error fell from 12.4% to 2.9%.
*Holds when:* busy lockers, several ship options; the baseline is a legacy proportion rule, not first-come-first-served.
*Breaks if:* low demand (first-come-first-served is as good) or poor forecasts. The constraint is on expected occupancy, so it gives no overflow probability guarantee [I]. Overbooking is left to future work.
*Dwell probabilities:* **the paper does not print the 0–6 day probabilities.** Figure 1 (zip 98109, weeks 14–23 of 2018) shows mean dwell of about 0.65–0.85 days (two-day), 0.85–1.3 (standard) and 1.3–1.9 (returns) [C, my reading].

**D3. Suárez, Deza, Raviv, admission and assortment (B25; preprint).**
*Model:* average-cost MDP over a daily cycle: relocate parcels to the smallest fit, admit arrivals with occupancy known, then memoryless pickup.
*Data:* synthetic Poisson demand; pickup probability per cycle 0.25, 0.33, 0.5; load 0.8–1.2.
*Result:* always-accept optimal in 647 of 648 two-size cases and 221 of 270 multi-size cases; largest gap 0.10%. At pickup 0.5 it was optimal in all cases tested. Swapping in other finite dwell laws changed cost by under 1% (cost only, not optimality).
*Holds when:* one priority class, free relocation, admission at deposit.
*Breaks if:* priority classes, commitment at order time, costly relocation, age-dependent pickup.

**D4. Zhou and Kulcsar, routing with stochastic pickup (B26; preprint).**
*Model:* multi-day routing and home/locker assignment with a joint chance constraint on overflow; i.i.d. dwell and unit parcels.
*Data:* synthetic; 5 compartments per locker, dwell 1/2/3 days with 0.6/0.3/0.1, 5% risk.
*Result:* ignoring carry-over gives true violation probability 32.8%; using expected occupancy 14.8%; apparent savings only 0.3% and 0.2%. With 4 compartments: 53.5% and 22.0%.
*Holds when:* dwell independent and identical, demand known in advance, empty start.
*Breaks if:* shared shocks (weather, holidays), sizes, dynamic orders, large networks.

**D5. Sailer, Klein, Steinhardt, probabilistic locker options (B88; preprint).**
*Model:* each locker has a backup shop; checkout shows the probability of getting the locker; the compartment is committed only at allocation time.
*Data:* synthetic, 10 facilities, pickup 60/20/20% on days 1–3.
*Result:* silent redirection 13.4%. Offering lockers only with a worst-case guarantee cut locker share from 86.6% to 78.9% for no real satisfaction gain. Truthful probabilities cut redirection to 5.5–8.6% and raised satisfaction 12.8% (first-come allocation).
*Holds when:* customers react to probabilities and accept the fallback.
*Breaks if:* no nearby fallback, probabilities ignored or distrusted, sparse network.

### Location, pricing, routing

**D6. Akkerman, Dieter, Mes, dynamic selection and pricing (B27).**
*Model:* choose which lockers to offer and at what price per customer; logit choice; routing after cut-off; capacity consumed at booking.
*Data:* synthetic benchmarks and Amazon Seattle orders (about 700 a day, 299 points).
*Result:* against home-only: no pricing 9.8%, static 13.8%, best earlier benchmark 17.0%, their policy 20.8%.
*Holds when:* choice parameters are right and each day is self-contained.
*Breaks if:* multi-day dwell. In the real case no locker fills, so it says nothing about full lockers.

**D7. Lyu and Teo, Locker Alliance (B5).**
*Model:* logit choice on distance and site type, then facility location.
*Data:* Singapore courier, Jan–Mar 2016: 28,953 addresses, 29 lockers, 1,680 pickups.
*Result:* monthly median retrieval 7.49 / 6.36 / 6.97 h; about three quarters within 24 h; a locker within 1 km reduces a locker's volume; 250 m coverage recommended; in the optimised (modelled) network lockers range from about 2 to 20 parcels a day, median 6–8. Out-of-sample volume correlation 0.77 but mean relative error 54%.
*Holds when:* dense city, early adoption (about 1% of volume).
*Breaks if:* low density, mature adoption, full lockers (not modelled) [I].

**D8. Grabenschweiger et al., heterogeneous locker boxes (B89).**
*Model:* home or locker with compensation; parcel and slot sizes with packing; single period.
*Data:* generated, 25–75 customers.
*Result:* real sizes cost 1.57% more than unit sizes; giving most space to large slots was best in all mixes (one customer's parcels may share a slot).
*Holds when:* compensation binds, not capacity. *Breaks if:* one parcel per slot, tight capacity, carry-over. It conflicts with D12's preference for small and medium, plausibly because of slot sharing [I].

**D9. Tilk, Olkis, Irnich, VRP with delivery options (B90).**
*Model:* ranked location/time-window options, capacitated shared locations, minimum share of first preferences; exact branch-price-and-cut.
*Result:* requiring 100% first choice rather than 60% costs about 22% more; removing location capacity cuts cost about 7%.
*Holds when:* static, day-ahead demand. *Breaks if:* locker availability is time-dependent and stochastic (listed as open).

**D10. Boysen, Fedtke, Schwerdfeger, survey (B91).**
Qualitative classification. Customer travel distance is a main success factor; location and layout are interdependent; sending parcels from lockers turns truck routing into pickup-and-delivery and is an open gap. Predates the stochastic-dwell literature.

**D11. Liu et al., mobile lockers (B92).**
*Model:* choose stop-overs over a day with time windows, capacity 20; hybrid Q-learning.
*Data:* random coordinates only.
*Result:* average delay 8.9–10.1 min vs 114–121 for a genetic algorithm; first-time fulfilment 77.5–96.3%.
*Holds / breaks:* no field validation. No open mobile-locker paper with real data was obtained.

**D12. Kahr, locations and layouts (B3).** Read in key passages, not end to end.
*Model:* siting plus compartment layout under demand scenarios and budget; a fixed replenishment rate discounts capacity for late pickups.
*Result:* prefers small and medium compartments; return on investment averaged 75.7% under its pricing and lockdown assumptions.
*Holds when:* demand exceeds buildable supply. *Breaks if:* low demand, or day-to-day pickup variance (a fixed rate hides overflow [I]).

### Observed operations

**D13. Leung, Lachapelle, Burke, Australia Post (B85).**
*Data:* 867,914 pickup records, 51 Queensland lockers, 2013–2017; dwell from ready notification to collection; 48 h deadline.
*Result:* monthly **mean** stabilised about 15–16 h; weekday means 13–15 h, Saturday 33 h, Sunday 62 h; regional lockers faster; weekday collections outside 9–17 h were 40.1% (central) and 46.8% (non-central); central Brisbane weekdays show three peaks. No quantiles.
*Caveat:* the abstract prints "15.53 mins", evidently a unit error [I].

**D14. TØI 1959/2023, PostNord Norway and Swipbox (B86).**
*Data:* 2021–22; placement to collection; regional columns from Swipbox, a locker vendor. Table 5.1 prints an impossible period "01.05.2022–31.04.2023".
*Result:* table in section 3. By drop-off day, Friday parcels sit longest (mean 36 h). Shops fastest, transit hubs about 3 h above average. Size changes little (large about 28 h, medium 31, small 32).
*Holds for:* Nordic public lockers, mostly app-era, weekday daytime drop-off. *Breaks if:* used for residential lockers, or other deadline regimes.

**D15. Diehl thesis, Seattle building (B23).**
*Data:* 133 units, 55 compartments (19/28/8), 214 days in 2020.
*Result:* median 4.2 h, mean 12.5 h, 84% within 24 h, 99% within a week; courier interarrival 43.7 min, 3.8 parcels per visit; no late fee.
*Holds for:* a residential building only. *Breaks if:* applied to street or shop lockers.

**D16. ERGP, access to parcel delivery infrastructure, June 2024 (B61).** Read in full.
*Data:* regulator survey. *Result:* about 110k lockers at end-2022 in 117 networks; 2022 parcel shares in 11 countries: lockers and home boxes 9.5%, shops and outlets 16.5%, home 74%; lockers 15% open, 65% closed, rest unanswered; operating cost €500–1,000 per locker a year; recurring user complaints: short pickup windows, redirection when full or broken, missing PIN, small compartments. Access duties floated only for operators with significant market power.
*Limit:* incomplete national data.

**D17. Thiele, WIK Discussion Paper 505, December 2023 (B62).** Read in full (German).
*Result:* Sweden 2022: over 7,000 stations, about 1,000 neutral; German permits for public ground take 1–3 years; walking/cycling pickup falls off beyond about 400 m; competitors are unlikely to use an incumbent's opened network (branding, data, IT, quality); no comprehensive empirical study yet shows lockers beat home delivery on emissions.
*Limit:* qualitative, Germany-centred.

**Deep reads asked for but not obtained:** B6 (403 on the second attempt), B10 (repository returned an empty file), Mancini–Gansterer (403, abstract only), Dumez et al. (HAL refused), Raviv 2023 (closed; chapter B96 summarises it), the Janinhoff et al. review (repository timed out).

---

## 3. Dwell time: public networks and refitted models

### 3.1 Public-network dwell data

Share **collected** within the time shown.

| Source, place, data years | 2 h | 12 h | 24 h | 48 h | Other | Mean |
|---|---|---|---|---|---|---|
| PostNord Norway 2022 [V] (B86) | 15% | 52% | 62% | 77% | — | 31 h |
| Swipbox, Nordics, 2022–23 [V, vendor] | 15% | 44% | 52% | 68% | — | 32 h |
| Swipbox, W. Europe excl. Nordics [V, vendor] | 11% | 58% | 64% | 81% | — | 27 h |
| Swipbox, E. Europe [V, vendor] | 19% | 69% | 78% | 91% | — | 20 h |
| Singapore courier, 2016 [V] (B5) | — | — | ~75% | — | median 6.4–7.5 h | — |
| Australia Post Queensland, 2013–17 [V] (B85) | — | — | — | — | weekend much longer | 15–16 h |
| Hive Box China, 2021–24 [S] | — | — | — | — | 6.9–8.0% paid an overstay fee (18 h free) | — |
| Posten Norway [S, page refused] | — | — | — | — | >90% within 4 days | 26.5 h |
| *Seattle building, 2020 (residential, for contrast)* [V] | — | — | 84% | — | 50% at 4.2 h, 99% at 168 h | 12.5 h |

PostNord 2021–22 cumulative curve, chart-read and rescaled to parcels with known timestamps (88%) [C, I]: 1 h 7%, 2 h 15%, 8 h 47%, 16 h 53%, 24 h 62%, 48 h 77%, 72 h 85%, 96 h 91%, 120 h 94%.

Independent sources: TØI/PostNord, Australia Post, the Singapore courier (Swipbox is a fourth, vendor-supplied). No dwell data was found for InPost, DHL, Cainiao, Korea, Vinted, Allegro, Sameday or any African network. Hive Box lockers are largely residential.

**Note the overnight plateau.** PostNord climbs from 7% at 1 h to 47% at 8 h, then only to 53% at 16 h and 62% at 24 h. A smooth distribution of elapsed time cannot reproduce this; model pickup in clock time.

### 3.2 Fits and implied share still uncollected

Least squares on cumulative probability. "Obs." rows are data; fitted values are [I].

| Data / model | Parameters (hours) | RMSE (points) | 24 h | 36 h | 48 h | 72 h | 96 h |
|---|---|---|---|---|---|---|---|
| **PostNord obs.** | — | — | 37.5 | — | 22.7 | 14.8 | 9.1 |
| lognormal | μ 2.475, σ 1.733 | 2.9 | 34.3 | 26.1 | 21.0 | 14.9 | 11.4 |
| Weibull | k 0.643, λ 24.17 | 3.4 | 37.0 | 27.5 | 21.1 | 13.3 | 8.8 |
| log-logistic | α 11.97, β 0.964 | 3.2 | 33.8 | 25.7 | 20.8 | 15.1 | 11.8 |
| **two lognormals** | w 0.528; (μ 1.157, σ 0.904), (μ 3.853, σ 0.809) | **1.0** | 38.3 | 29.9 | 23.2 | 14.2 | 9.0 |
| **Nordics obs.** | — | — | 48 | — | 32 | — | — |
| Weibull | k 0.570, λ 37.72 | 2.2 | 46.2 | 37.8 | 31.7 | 23.6 | 18.2 |
| **W. Europe obs.** | — | — | 36 | — | 19 | — | — |
| lognormal | μ 2.412, σ 1.611 | 4.1 | 31.7 | 23.4 | 18.2 | 12.4 | 9.1 |
| **E. Europe obs.** | — | — | 22 | — | 9 | — | — |
| lognormal | μ 1.901, σ 1.451 | 2.4 | 18.9 | 12.3 | 8.7 | 5.1 | 3.3 |
| **Singapore** (two points only) | lognormal median 7, σ 1.83 | exact | 25 | 18.5 | 14.6 | 10.1 | 7.6 |
| **Seattle obs.** (residential) | — | — | 16 | — | — | — | — |
| lognormal | μ 1.438, σ 1.732 | 0.4 | 15.8 | 10.8 | 8.0 | 5.1 | 3.6 |
| Weibull | k 0.555, λ 8.11 | 0.3 | 16.1 | 10.1 | 6.8 | 3.5 | 1.9 |
| mixture, slow part fixed 20 h, σ 1.2, weight 0.2 | fast μ 1.067, σ 1.515 | ~1 | 15.3 | 10.1 | 7.2 | 4.2 | 2.8 |
| mixture, slow part fixed 48 h, σ 0.7, weight 0.1 | fast μ 1.173, σ 1.580 | ~1.5 | 17.6 | 12.3 | 8.9 | 5.0 | 3.0 |
| **Current simulation law** | lognormal median 10, σ 1.0 | — | 19.1 | 10.0 | 5.8 | 2.4 | 1.2 |

Reading:
- **Seattle:** three quantiles do not identify a two-component mixture; the two rows are assumptions that both fit. A "never collects" component fits to zero. The share uncollected at 72 h spans 3.5–5.1% across fits.
- **Public:** the two-lognormal fit on nine PostNord points is the best. Its two parts have medians about 3 h and 47 h.
- **The chart-derived curve carries reading error of a few points.** For the simulation, interpolating the empirical CDF is safer than any parametric form.

### 3.3 Recommended simulation defaults [I]

- Public default: the PostNord mixture (or its empirical CDF). Fast scenario: E. Europe. Slow: Nordics. Residential: Seattle lognormal.
- Separate "never collected" from "slow": the data above are censored by return deadlines, so no source identifies the true no-show rate.

---

## 4. Pickup by hour and weekday; deadlines, reminders, fees

**PostNord, share of pickups by weekday** [C]: Mon 15, Tue 17, Wed 19, Thu 19.5, Fri 18, Sat 7.5, Sun 3.5 %.
**PostNord, time of day** [C]: 00–06 1, 06–09 2, 09–12 10, 12–15 21, 15–18 35, 18–24 31 %.
**PostNord drop-off** (arrivals): weekdays only; about one third 09–12, 39% 12–15, 18% 15–18, 9% 18–24 [V for the 12–15 figure; others from the report summary].

**Australia Post, non-central lockers, % of that day's pickups in each clock hour** [C, approximate]:

| Hour label | 5 | 6 | 7 | 8 | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 | 19 | 20 | 21 | 22 | 23 | 24 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Mon–Thu | .5 | 1.3 | 2.4 | 3.5 | 5 | 5.7 | 6 | 6.7 | 6 | 6 | 7.3 | 11.5 | 15 | 11 | 6 | 3.7 | 2.2 | 1 | .6 | .3 |
| Saturday | .8 | 1.7 | 3.7 | 8 | 11 | 11.5 | 11.1 | 9.4 | 7.6 | 6.8 | 6.7 | 5.7 | 4.6 | 3 | 2 | 1.5 | 1.2 | .8 | .6 | 1.1 |
| Sunday | .1 | .5 | 1.4 | 3.5 | 6.3 | 8.3 | 9 | 8.8 | 8.4 | 8.6 | 8.6 | 8.6 | 7.9 | 6.2 | 4.2 | 3.7 | 2.6 | 1.5 | .6 | .3 |

**Deadlines in force:** InPost 48 h [V]; Australia Post 2 business days [V]; DHL Germany usually 7 days [V]; Sameday 36 h [S].
**Deadlines, reminders, fees — effect on dwell:** no causal measurement was found.
- Hive Box, May 2020: charging after 12 h raised the share collected within 12 h by 5 points (company claim, days of data, no control) [V for the claim]; after backlash the free period was extended to 18 h [V].
- A 2025 Transport Policy stated-preference study says reward plus penalty speeds collection [S; publisher refused].
- Seattle simulation: limiting time-to-pickup helps occupancy [V]; reminders are suggested but untested.

**Parcels per compartment per day** (my arithmetic) [I]:
- InPost Poland 2024: 577.5m locker parcels / 366 / about 3.5m compartments = **0.45** (0.43 on year-end compartments).
- Hive Box 2023: 6.463bn delivered / 365 / 29.9m compartments (May 2024) = **0.59**.
Both are network-year averages; peaks are higher.

**First-attempt failure or redelivery:** Japan official redelivery 7.6% (Apr 2026), 8.3% (Oct 2025), 8.4% (Apr 2025) [V]; Australia about 10% (operator figure quoted in B85) [V]; one South American retailer up to 20% (HBR, 2023-11-28) [V]; Spain 10–15% [S]; no measured UK first-attempt rate found.

**Africa, India, Southeast Asia:** only adoption surveys: Vietnam 557 locker users (Innovative Marketing, 2024) [A]; Thailand 397 consumers (Sustainability, 2026) [A]; Malaysia 444 (Acta Logistica, 2023) [V]; Mumbai 1,022 (2025) [S]; Singapore national network in an OECD 2021 review [V]. **No peer-reviewed or official locker-usage evidence was found for Africa.**

---

## 5. When is "always accept" right? (B25 vs B19 and B21)

No contradiction: they answer different questions.

| Assumption | Suárez et al. | Sailer / Amazon |
|---|---|---|
| Admission moment | at deposit, occupancy known | at order time, days ahead |
| Reserving against | a later larger parcel | a later-booking, higher-value class |
| Classes | one | two or more, premium books late |
| Pickup law | same, memoryless | differs by class |
| Relocation | free, daily | none |
| Guarantee | physical fit now | fit on a future date |

**A public network with a 48–72 h window and a no-show tail** [I]:
- The window alone does not set the regime. **Commit timing and class mix do.** One class, decided at loading: accept everything that fits. Promises at order time mixed with shorter-lead services (express, same-day, drop-off, returns): the Sailer/Amazon regime, where first-come-first-served lets long-lead orders block short-lead ones.
- A truncated window makes pickup age-dependent: an uncollected parcel becomes more likely to stay until expiry. Use conditional dwell by age.
- Removal lag extends blocking beyond the window (Amazon: 3-day window, support up to 6 days).
- **No work read models a public network's never-collect tail plus removal lag.** That is an open problem.

---

## 6. Where the simulation disagrees with the literature

Compared with `sim/RESULTS.md` and `sim/locker_sim.py` as read on 2026-12-24.

### 6.1 Timing of reservation
- **Simulation:** reserving at order creation leaves 35–56% of compartment time held empty; reserving at dispatch 4–11%; "no reservation" places most first-choice but fails at the door.
- **Literature:** no source measures this waste, so the "about half" figure is **neither confirmed nor refuted**. Amazon and Sailer do admit at order time, but against *forecast* occupancy on the delivery day, not by blocking a physical compartment; assignment comes later. DHL NL planned to hide predicted-full lockers at checkout [V]. Sailer's probabilistic design shows that worst-case guarantees are safe but lose locker share.
- **Verdict:** agrees that physical holding from order time is wasteful; disagrees with any conclusion that order-time control is unnecessary.
- **Missing:** a fourth arm: soft promise at checkout on forecast occupancy (quota or probability, with class priority and overbooking), hard size reservation at van loading from actual occupancy and residual dwell, door bound at deposit.

### 6.2 Spread of demand across lockers
- **Simulation:** results are very sensitive to unevenness (Zipf weight 0.6).
- **Literature/operators:** agrees. Matkahuolto 2026 locker redirects 16.7% (August) to 25.9% (November); the busiest ten show 50–87% (column unlabelled; reading it as redirect share is my inference); not all redirects need be capacity [V]. DHL NL: heavily right-skewed load, rarely full, only five lockers ever fully occupied in the window [V]. Singapore model: 2 to 20 parcels a day. InPost 2025 average utilisation: Poland 74.4%, Eurozone 61.6%, UK&I 86.8% (102.2% in 2024); definition not given [V].
- **No Gini coefficient or full percentile table of real locker occupancy was found.**
- **Missing:** calibrate skew to a redirect share (17–26% is one benchmark) and sweep it; report fullness per size class, since total utilisation hides it.

### 6.3 Second visits and redirects
- **Simulation:** at load 0.6 with dispatch reservation, 26% planned redirect and under 1% with no locker.
- **Literature:** Matkahuolto's redirect level is close; average backup distance 1.1 km [V]. Amazon rejected 20% of requests at checkout in 2017, a refusal, not a second visit. **No published second-van-visit rate was found.**
- **Missing:** customer acceptance of a redirect (distance, consent), rather than automatic neighbour placement.

### 6.4 Dwell: the largest gap
- **Simulation:** median 10 h, σ 1.0, giving 5.8% uncollected at 48 h.
- **Public data:** 9% (E. Europe), 19% (W. Europe), 23% (PostNord), 32% (Nordics) at 48 h.
- **Effect [I]:** occupancy and locker-full rates are understated against every public market in the data; expiry at 24–48 h windows is much higher than modelled; the 2.5% no-show parameter is unsupported by any source. The window comparison should be rerun.

### 6.5 Load levels
- **Simulation:** loads up to 0.9 parcels per compartment per day, default 0.6.
- **Operators:** network-year averages of about 0.45 (InPost Poland) and 0.59 (Hive Box) [I].
- **Effect:** 0.6 is already busy as a network average; 0.75–0.9 represents hot lockers or peaks.

### 6.6 Also missing
Clock-time pickup (overnight plateau, weekends); weekday-only drop-off; Friday carry-over; correlated shocks (Zhou); priority classes; returns and sending from lockers (Boysen, Amazon); holiday dwell lengthening (Seattle mean pickup rose 19% from June to December).

---

## 7. Topic syntheses (updated)

1. **Location.** 250 m (Singapore, modelled on revealed choice), 400 m (WIK), 500 m median stated (Poland), under 350 m in the best urban networks (Last Mile Experts). Set radius per site type. A nearby locker cannibalises volume (D7).
2. **Capacity.** Carry-over must be modelled (D4). Admission value depends on classes and commit timing (section 5). Public dwell is much longer than residential (section 3).
3. **Routing.** Delivery-option VRPs are mature but assume static capacity (D9). Time-dependent stochastic capacity is only now being modelled (D4). Operating locker runs separately from home runs is proposed at VeRoLog 2026 (preliminary).
4. **Adoption.** Home remains the main choice (74% in ERGP's 2022 countries, 85.9% of German B2C per a 2026 study). Stated willingness to pay is low.
5. **Environment and cost.** Courier-side gains are large; the customer trip decides the net result, and WIK finds no comprehensive empirical proof. BCG: carriers estimate 30–40% cheaper than doorstep.
6. **Open networks.** Most are closed (65% of networks in ERGP). WIK expects competitors to avoid an incumbent's opened network, which favours a neutral operator. Vienna allows only neutral boxes on municipal ground. BCG's 2021 case for an orchestrator is a model, not evidence.
7. **Security and access.** No peer-reviewed data on pickup-code abuse or vandalism was found. Locker height is the main accessibility complaint (Citizens Advice, 2026).
8. **Emerging markets.** Evidence is surveys and company material only.
9. **Beyond parcels.** Medication and donor-milk lockers have small qualitative studies only.
10. **Forecasts and open problems.** Section 10.

---

## 8. Experts and industry (dated)

| # | Who | When | Claim and number | Tag, source |
|---|---|---|---|---|
| 1 | ERGP | Jun 2024 | 117 locker networks, ~110k lockers (end-2022); 15% open, 65% closed; OPEX €500–1,000 per locker a year | [V] https://ec.europa.eu/docsroom/documents/60374/attachments/1/translations/en/renditions/native |
| 2 | S. Thiele, WIK 505 | Dec 2023 | Permits 1–3 years; uptake drops beyond ~400 m; ~€30,000 per station (citing 2021 work) | [V] https://epflicht.ulb.uni-bonn.de/download/pdf/762221 |
| 3 | Junk, Niederprüm, WIK 542 | Dec 2025 | Sites are becoming the bottleneck for new entrants in Germany | [V, locker passages only] https://www.wik.org/fileadmin/user_upload/Unternehmen/Veroeffentlichungen/Diskus/2025/WIK_Diskussionsbeitrag_Nr_542.pdf |
| 4 | Last Mile Experts | Jun 2025 | 184,400 lockers across carriers (2024); up to 1,500 parcels per courier-day to lockers at peak vs 150–250 to door | [V] https://lastmileexperts.com/wp-content/uploads/2025/06/Last-Mile-Experts-Out-of-Home-Delivery-in-Europe-2025-Report.pdf |
| 5 | Last Mile Experts | Jun 2026 | 355 networks in 31 countries; suggested out-of-home share 40–80%; best urban networks under 350 m | [V, public teaser] https://lastmileexperts.com/wp-content/uploads/2026/05/Teaser-OOH-REPORT.pdf |
| 6 | Last Mile Experts | 2026 | Up to 1,400 parcels a day to out-of-home vs 100–150 to door | [V, teaser] https://lastmileexperts.com/wp-content/uploads/2026/03/The-Ultimate-OOH-Delivery-Handbook-Teaser.pdf |
| 7 | InPost | 23 Sep 2026 | 68,925 lockers (Q2 2026); Poland payback 12.1 months (2025); utilisation 74.4 / 61.6 / 86.8%; useful life 15 years; cost per locker PLN 58.5k (FY25) | [V] https://inpost.eu/sites/default/files/2026-09/2026.09.23%20InPost_Company%20Presentation.pdf |
| 8 | InPost and bidders | 9 Feb 2026 | Offer valuing InPost at about €7.8bn | [V] https://inpost.eu/sites/default/files/2026-02/2026.02.09%20-%20InPost%20presentation.pdf |
| 9 | Sameday (L. Baltaru), via The Diplomat | 3 Jun 2026 | ~6,400 out-of-home points, ~500,000 compartments in Romania | [V, press] https://www.thediplomat.ro/2026/06/03/sameday-ends-2025-with-1-6-billion-ron-in-revenue-and-135-million-parcels-delivered/ |
| 10 | Sameday, via ZF English | 29 Oct 2025 | €80m invested in a year including lockers | [V, press] https://www.zfenglish.com/companies/parcel-delivery-company-sameday-has-invested-eur80m-in-technology-22938694 |
| 11 | BCG (Amar, Chandra, Ullrich) | 3 Feb 2026 | Carriers estimate out-of-home costs 30–40% less; last mile is 50–60% of cost | [V] https://web-assets.bcg.com/pdf-src/prod-live/how-cost-intelligence-is-reshaping-parcel-logistics.pdf |
| 12 | BCG | 24 Jun 2021 | Modelled: 66% fewer carrier vehicle miles, 15% lower cost; independent orchestrator | [V] https://www.bcg.com/en-gb/publications/2021/solving-the-package-delivery-system-problems-with-a-new-ecosystem |
| 13 | McKinsey (Joerss et al.) | Sep 2016 | Last mile often reaches or exceeds 50% of parcel cost | [V] https://karriere.mckinsey.de/~/media/mckinsey/industries/travel%20logistics%20and%20infrastructure/our%20insights/how%20customer%20demands%20are%20reshaping%20last%20mile%20delivery/parcel_delivery_the_future_of_last_mile.pdf |
| 14 | McKinsey | 28 Oct 2024 | ~20% saving for a pure locker network at full utilisation | [S] https://www.mckinsey.de/publikationen/2024-10-28-ooh-delivery |
| 15 | BPEX study; Rico Back | 15 Jul 2026 | 85.9% of German B2C parcels still go to the door; intensity of use matters more than station count | [V, trade press] https://transport-online.de/news/kep-studie-paketstation-statt-haustuer-wie-sich-die-zustellung-veraendert-191116.html |
| 16 | Citizens Advice | Jul 2026 | 76% used an out-of-home option; locker height is the main access issue | [V] https://assets.ctfassets.net/mfz4nbgura3g/5MIah1MvBZuV907zDcTkVc/87e0ff813eae6ebb82855837277bde9f/Accessible_version_OOH_delivery_report__2_.pdf |
| 17 | Jaeger, Schoppa, Klein, VeRoLog Bath | 6–9 Jul 2026 | Run locker replenishment as separate multi-trips (preliminary) | [V, abstract] https://verolog2026.sciencesconf.org/data/pages/VeRoLogAbstractBooklet.pdf |
| 18 | Bakla, Fontaine, VeRoLog | Jul 2026 | Mid-tour replenishment of mobile lockers cuts cost ~27% (numerical) | [V, abstract] same booklet |
| 19 | Ghiani et al., VeRoLog | Jul 2026 | Free capacity known only on arrival; MDP with reassignment | [V, abstract] same booklet |
| 20 | İslim, Çatay, VeRoLog | Jul 2026 | Lockers give 14.5% average cost saving in urban simulations | [V, abstract] same booklet |
| 21 | VeRoLog Trento session | 16–19 Jun 2025 | Includes customer acceptance for mobile home-delivery lockers | [V, programme] https://verolog2025.unitn.it/2025.06.11_Program_.pdf |
| 22 | Zehetner, Pichler, Knogler (KEBA), Parcel+Post Expo | 2025 (write-up 29 Oct) | Solar vs swappable battery (topics only; vendor) | [V] https://www.keba.com/en/news/logistics-solutions/parcel-post-expo-25 |
| 23 | T. Drunga (Omniva), UPU webinar | 11 Nov 2025 | ~5,000 lockers in pan-Baltic networks; battery units, one swap a year | [V, slides] https://www.upu.int/getmedia/22da5783-730e-46b5-92c2-bf4fca982393/LastMileDeliveryWebinar11November2025Presentations.pdf |
| 24 | Fraunhofer IAO | 27 Jun 2024 | Mobile parcel station "GreenPickUp" (programme only) | [V] https://iao.fraunhofer.de/content/dam/iao/images/veranstaltungen/greenpickup_mobilwandel2035_fl-6-24.pdf |
| 25 | Kokkinou et al., TRB annual meeting | Jan 2024 | Stimulating locker use (no number) | [S] https://pure.buas.nl/en/publications/stimulating-the-use-of-parcel-lockers-to-improve-the-sustainabili/ |
| 26 | Pitney Bowes index | 2026 (2025 data) | US 23.1bn parcels, 31bn forecast 2031 | [D] https://www.pitneybowes.com/us/shipping-index.html |

No World Bank or UPU **report** finding on lockers is claimed: the ones searched showed none.

---

## 9. Evidence-backed design rules

1. Store deposit, notification and collection timestamps per parcel from day one; dwell differs by market, site type and weekday (B85, B86) [V].
2. Do not calibrate public lockers from building lockers (section 3) [V data, I rule].
3. Model pickup in clock time, with overnight and weekend effects (B85, B86) [V].
4. Treat free capacity as uncertain and count carry-over in any capacity check (B26) [V].
5. Separate three commitments: promise at checkout, size reservation at loading, door at deposit; make each configurable (B19, B21, B88) [I from V].
6. Add priority classes before building clever admission; with one class and late commitment, accept what fits (B25) [V].
7. Reserve by service level using per-locker forecasts where lockers are busy; skip it where they are not (B21) [V].
8. Make overbooking a per-size parameter with a measured risk target (B19 journal abstract [A], B26 [V]).
9. Offer a nearby fallback and tell the customer the chance of getting the first choice (B88, preprint, synthetic) [V].
10. Publish redirect rate per locker; use it to decide where to add capacity (B94) [V data, I rule].
11. Allow upsizing into larger compartments, but report fullness by size (B93) [V].
12. Choose compartment mix from local parcel data; studies disagree on large slots (B89 vs B3) [V].
13. Make pickup windows, reminders and fees configurable and A/B-testable; no causal evidence exists, and fees drew backlash in China [V].
14. Include removal of expired parcels as an operational event with lag (B21) [V].
15. Set coverage per site type: about 250 m dense city, 350–500 m elsewhere (B5, B62, LME) [V].
16. Count cannibalisation when adding a nearby locker (B5) [V].
17. Offer prices or incentives that steer to lockers with room (B27, simulation) [V].
18. Keep customer travel in emissions reporting (B54 [S], B62 [V]).
19. Build for neutrality: per-carrier data separation, direct courier deposit, neutral branding, open APIs, clear liability (B62, B61) [V, rule I].
20. Allow long permit lead times in rollout plans (B62) [V].
21. Support battery or solar, offline operation (items 22–23 in section 8) [I from V].
22. Provide low compartments and non-visual interaction (B72 [D], Citizens Advice [V], B71 [D]).
23. Make PIN delivery reliable and multilingual (B73 [D], B61 [V]).
24. Do not rely on short-range wireless alone to unlock (B64, B68) [D].
25. Handle sending and returns as first-class flows (B91, B21) [V].
26. Plan for seasonal peaks in both volume and dwell (B23) [V].

---

## 10. Open problems worth building for [I unless cited]

1. Public-network dwell with a true never-collect component and removal lag (no source).
2. Checkout promise plus loading-time assignment, compared head to head with order-time and loading-time reservation (no source).
3. Real distributions of occupancy across lockers, by size (only fragments).
4. Causal effect of windows, reminders and fees.
5. Stochastic, time-dependent capacity inside large routing problems (B90, B26).
6. Customer acceptance of redirects.
7. Open versus closed network outcomes (B61 lacks data).
8. Locker demand, dwell and payment behaviour in African markets.
9. Pickup-code abuse, tamper and vandalism rates.

---

## 11. Access note

- **Refused, not worked around:** 403 at MDPI (second attempt for B6), ScienceDirect, parcelandpostaltechnologyinternational.com, sameday.ro, pure.buas.nl, ofcom.org.uk, inpost.co.uk, jiemian.com, Mancini–Gansterer publisher and repository; INFORMS PubsOnLine, Penn State Pure, ITF/OECD site and Springer login (round 1); trid.trb.org and mckinsey.de reset or refused connections; HAL bot protection; TAU repository (Raviv).
- **Other failures:** HKEX Hive Box application proof returned 404; several repositories timed out or returned empty files; speedpost.com.sg expired certificate; Crossref, OpenAlex and Semantic Scholar rate limits (round 1).
- **Not obtained:** full Last Mile Experts 2026 report (needs an e-mail subscription); any Sameday investor deck; transcripts from Leaders in Logistics or MIT CTL; EURO, POMS or INFORMS meeting abstracts on lockers; a Fraunhofer locker study with results; CNKI (not queried directly).
- **Not found:** dwell data for InPost, DHL, Cainiao, Korea, Vinted, Allegro, Sameday; second-visit rates; a Gini or percentile table of locker occupancy; Africa usage evidence.
- **Weakest links:** hour/weekday curves and the PostNord nine-point curve are chart readings; regional dwell columns are vendor data; round-1 [D] items were not re-checked.
