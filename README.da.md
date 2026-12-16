<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/images/logo-dark.png">
    <img src="docs/images/logo.png" alt="Røros Hetta til Home Assistant" width="520">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Dinnsen/ha-roros-hetta/releases"><img alt="Version" src="https://img.shields.io/github/v/release/Dinnsen/ha-roros-hetta?style=flat-square&label=version&color=F0703A"></a>
  <a href="https://github.com/Dinnsen/ha-roros-hetta/releases"><img alt="Downloads" src="https://img.shields.io/github/downloads/Dinnsen/ha-roros-hetta/total?style=flat-square&label=downloads&color=F0703A"></a>
  <a href="https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dinnsen&repository=ha-roros-hetta&category=integration"><img alt="Marketplace: brugerdefineret" src="https://img.shields.io/badge/Marketplace-brugerdefineret-41BDF5?style=flat-square&logo=homeassistant&logoColor=white"></a>
  <img alt="Home Assistant 2025.2+" src="https://img.shields.io/badge/Home%20Assistant-2025.2%2B-18BCF2?style=flat-square&logo=homeassistant&logoColor=white">
  <img alt="Bluetooth: lokal" src="https://img.shields.io/badge/Bluetooth-lokal-2563EB?style=flat-square&logo=bluetooth&logoColor=white">
  <a href="https://github.com/Dinnsen/ha-roros-hetta/actions/workflows/tests.yml"><img alt="Tests" src="https://img.shields.io/github/actions/workflow/status/Dinnsen/ha-roros-hetta/tests.yml?branch=main&style=flat-square&label=tests"></a>
  <a href="LICENSE"><img alt="Licens: MIT" src="https://img.shields.io/badge/licens-MIT-97ca00?style=flat-square"></a>
  <a href="https://buymeacoffee.com/dinnsen"><img alt="Buy Me a Coffee" src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-support-ffdd00?style=flat-square&logo=buymeacoffee&logoColor=black"></a>
</p>

# Røros Hetta til Home Assistant

🇬🇧 [Read this in English](README.md)

**Røros Hetta (Safera)** bringer din emhætte ind i Home Assistant – lokalt via
Bluetooth, uden sky og uden konto. Vælg blæsertrin, slå emhættens automatik til og fra,
dæmp lyset og skift dets farve, se hvor beskidt fedtfilteret er, og brug emhættens egen
sensor – temperatur, luftfugtighed, luftkvalitet og madlavningsaktivitet – i dine
automatiseringer.

Den er lavet til **Røros Hetta Sense**-emhætter, som bygger på **Safera**-platformen. En
emhætte eller sensor af et andet mærke bør også virke, hvis Safera-appen kan styre den via
Bluetooth – se [Understøttede emhætter](#understøttede-emhætter).

> [!NOTE]
> Uofficiel integration, ikke lavet af eller tilknyttet Røros Hetta eller Safera.
> Ingen af dem har et lokalt API, og Saferas sky kan ikke styre emhætten, så
> integrationen taler den samme Bluetooth-protokol som Safera-appen. Protokollen er
> afkodet fra appen, så du kan bruge din egen emhætte. Den kan holde op med at virke,
> hvis en firmwareopdatering ændrer den.

**Indhold:** [Funktioner](#funktioner) · [Understøttede emhætter](#understøttede-emhætter) · [Krav](#krav) · [Installation](#installation) · [Opsætning](#opsætning) · [Telefon-appen](#brug-telefon-appen-samtidig) · [Entiteter](#entiteter) · [Eksempler](#eksempler) · [Sådan virker det](#sådan-virker-det) · [Begrænsninger](#kendte-begrænsninger) · [Fejlfinding](#fejlfinding) · [Fjern integrationen](#fjern-integrationen) · [Privatliv](#privatliv)

## Funktioner

- **Blæseren som en blæser.** Alle emhættens trin – antallet læses fra emhætten selv – som
  procent, plus forvalget **auto**, hvor emhættens sensor styrer blæseren. Sluk er sluk,
  præcis som knappen i appen.
- **Lyset kan dæmpes.** Lysstyrken fordeles på emhættens lystrin, så scener og
  automatiseringer bare virker. Tændes det uden lysstyrke, kommer det tilbage på det trin,
  det havde.
- **Lysfarve (varm–kold).** Farveskyderen fra appen, 0–100 %.
- **Automatik.** *Automatisk blæser* og *Automatisk lys* som kontakter – emhættens egen
  registrering af madlavning, nu til brug i automatiseringer.
- **Filterstatus.** Hvor beskidt fedtfilteret er i procent, og knappen **Filter
  rengjort**, der nulstiller det, når det har været i opvaskeren.
- **Emhættens sensor.** Temperatur, luftfugtighed og luftkvalitet fra Safera-sensoren, og
  dens madlavningsaktivitet og alarmniveau – et langt bedre "der bliver lavet mad"-signal
  end et strømstik.
- **Komfurvagt.** Sensortilstand, gryde- og overfladetemperatur og en *Brandadvarsel*-
  sikkerhedssensor til emhætter med Saferas komfurvagt.
- **Fejl, du kan handle på.** En *Emhættefejl*-sensor med den motor, det spjæld, den
  strømforsyning eller lampe, der fejler.
- **Med det samme.** Emhætten sender sin tilstand, i samme øjeblik den ændrer sig – fra
  dens egne knapper, automatikken eller appen – og Home Assistant viser den med det samme.
- **Finder sig selv.** Bluetooth-opdagelse: emhætten dukker op under *Fundet* af sig selv,
  via værtens adapter eller en ESPHome Bluetooth-proxy.
- **Deler med appen.** Én kontakt frigiver Bluetooth-forbindelsen, så telefon-appen kan
  komme ind, og Home Assistant tager den selv tilbage bagefter.
- **Dansk og engelsk**, logo og ikon i lys og mørk udgave, og diagnostik med de rå data
  fra emhætten.

## Understøttede emhætter

| Emhætte | Status |
| --- | --- |
| Røros Hetta Sense, Safera-model IFU10CR-PRO | Testet |
| Andre Røros Hetta Sense-emhætter | Bør virke |
| Emhætter af andre mærker, som Safera-appen styrer via Bluetooth | Ukendt – send gerne en rapport |
| Safera Sense-komfurvagter med Bluetooth (sensorværdier, ingen blæser eller lys) | Bør virke |
| Saferas luftkvalitetssensorer (andet dataformat) | Endnu ikke |

Det er ikke nok, at der sidder en Safera-komfurvagt på emhætten: Safera-appen skal kunne
styre emhættens blæser og lys. Kan den det, finder Home Assistant også selv emhætten.
Protokollen er afkodet fra den app. Fortæl, hvordan din virker, med en
[emhætte-rapport](https://github.com/Dinnsen/ha-roros-hetta/issues/new?template=hood_report.yml) –
med diagnostik, så afkodningen kan tjekkes mod din firmware.

## Krav

- Home Assistant **2025.2** eller nyere med **Bluetooth**-integrationen.
- Bluetooth inden for rækkevidde af emhætten: en adapter på Home Assistant-værten **eller**
  en [ESPHome Bluetooth-proxy](https://esphome.io/components/bluetooth_proxy.html) med
  aktive forbindelser (`active: true`) – en ESP32 tæt på køkkenet er det mest stabile.
- En ledig Bluetooth-forbindelse (integrationen holder én forbindelse åben).

## Installation

### Med Marketplace (anbefalet)

[![Åbn Røros Hetta i Marketplace i din Home Assistant.](https://img.shields.io/badge/%C3%85bn%20i-Marketplace-41BDF5?style=for-the-badge&logo=homeassistant&logoColor=white)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=Dinnsen&repository=ha-roros-hetta&category=integration)

1. Tryk på knappen ovenfor, eller gå til **Indstillinger → Marketplace → ⋮ → Brugerdefinerede
   repositories** og tilføj `https://github.com/Dinnsen/ha-roros-hetta` som **Integration**.
2. Søg efter **Røros Hetta** og tryk **Download**.
3. Genstart Home Assistant.

Før Home Assistant 2026.11 hed Marketplace HACS: tilføj repository'et der på samme måde.

### Manuelt

1. Hent `roros_hetta.zip` fra den nyeste [udgivelse](https://github.com/Dinnsen/ha-roros-hetta/releases).
2. Pak den ud i `config/custom_components/roros_hetta/`.
3. Genstart Home Assistant.

## Opsætning

[![Åbn din Home Assistant og tilføj Røros Hetta.](https://my.home-assistant.io/badges/config_flow_start.svg)](https://my.home-assistant.io/redirect/config_flow_start/?domain=roros_hetta)

1. **Luk Safera-appen på telefonen.** Emhætten tillader én Bluetooth-forbindelse ad gangen.
2. Gå til **Indstillinger → Enheder og tjenester**. Emhætten står under **Fundet** – tryk
   **Tilføj**. Eller tryk **Tilføj integration**, vælg **Røros Hetta (Safera)** og vælg
   emhætten på listen.
3. Giv den et navn, hvis du vil. Integrationen forbinder, læser hvor mange blæser- og
   lystrin din emhætte har, og opretter entiteterne.
4. **Par den.** Emhætten taler kun med parrede enheder. Tryk på **OK-knappen** på
   emhættens Safera-sensor – den blinker blåt og er åben for parring i 3 minutter – og tryk
   så **Par med emhætten** på enhedssiden. Home Assistant parrer og forbinder; det skal kun
   gøres én gang. (Mens den venter, viser kontakten *Bluetooth-forbindelse*
   `needs_pairing: true`. Efter tryk på knappen parrer den forfra og prøver hvert 20.
   sekund i 3 minutter – den parrer kun der, mens emhættens vindue er åbent.)
5. **En genstart af Home Assistant kræver ingenting** med en lokal Bluetooth-adapter:
   forbindelsen holdes åben, mens Home Assistant genstarter, og overtages bagefter.
6. **Hvis forbindelsen mistes** (værten genstarter, strømsvigt): en parret
   emhætte lukker kun de telefoner ind, den kender, og Home Assistant er ikke én af dem.
   Home Assistant viser så en reparationsbesked, *tryk OK på emhætten*. Tryk én gang på
   OK-knappen: integrationen ser, at emhætten er åben for parring, og parrer og forbinder
   selv, uden knappen. Bemærk, at det også sker, når du trykker OK for at parre en telefon,
   mens Home Assistant er afbrudt.

### Indstillinger

| Indstilling | Hvad den gør | Standard |
| --- | --- | --- |
| **Frigivelsestid til telefon-appen** | Hvor længe emhætten er frigivet, når kontakten *Bluetooth-forbindelse* slukkes, før Home Assistant tager den igen. `0` holder den frigivet, til du tænder kontakten igen. | 10 min |

## Brug telefon-appen samtidig

Home Assistant holder forbindelsen til emhætten åben, så ændringer vises med det samme –
og imens kan Safera-appen ikke forbinde. Sluk kontakten **Bluetooth-forbindelse** (på
emhættens enhedsside) og åbn appen. Efter frigivelsestiden (10 minutter som standard)
forbinder Home Assistant igen af sig selv – eller tænd kontakten.

## Entiteter

Entitets-id'erne afhænger af det navn, du gav emhætten; du finder dem på enhedssiden.

| Entitet | Type | Beskrivelse |
| --- | --- | --- |
| *(emhætten)* | `fan` | Udsugningen: trin som procent, sluk og forvalget `auto`. Attribut `step`. |
| **Lys** | `light` | Tænd, sluk og lysstyrke over emhættens lystrin. Attributter `step`, `step_count`. |
| **Lysfarve (varm–kold)** | `number` | 0 % varm … 100 % kold, som skyderen i appen. |
| **Automatisk blæser** | `switch` | Emhætten styrer blæseren ud fra sin sensor. |
| **Automatisk lys** | `switch` | Emhætten tænder og slukker selv lyset. |
| **Bluetooth-forbindelse** | `switch` | Slukket frigiver emhætten til telefon-appen. Attributter `connected`, `needs_pairing`, `last_error`. |
| **Filter rengjort** | `button` | Nulstiller fedtfiltertælleren. |
| **Par med emhætten** | `button` | Parrer med det samme, når OK-knappen på sensoren har åbnet emhættens parringsvindue. |
| **Filter snavsgrad** | `sensor` (%) | Hvor beskidt fedtfilteret er. |
| **Blæsertrin** / **Lystrin** | `sensor` | De aktuelle trin, praktiske i automatiseringer. |
| **Motor 1 hastighed** / **Motor 2 hastighed** | `sensor` | Motorernes faktiske hastighed (motor 2 er slået fra som standard). |
| **Temperatur** / **Luftfugtighed** | `sensor` | Fra emhættens Safera-sensor. |
| **Luftkvalitetsindeks** | `sensor` | Sensorens luftkvalitetsindeks. |
| **Madlavningsaktivitet** / **Alarmniveau** | `sensor` (%) | Hvor meget madlavning sensoren ser, og komfurvagtens alarmniveau. |
| **Grydetemperatur** / **Overfladetemperatur** | `sensor` (°C) | Den varmeste gryde og kogepladens overflade. |
| **Sensortilstand** | `sensor` | Komfurvagtens tilstand: hvile, brandadvarsel, komfur afbrudt … |
| **Emhættefejl (detaljer)** | `sensor` | `ok` eller de dele, der fejler (motor1, valve_motor, lamp …). |
| **Sidste opdatering** | `sensor` | Hvornår emhætten sidst sendte data. |
| **Emhættefejl** | `binary_sensor` | Tændt, når en del af emhætten melder fejl. |
| **Brandadvarsel** | `binary_sensor` | Tændt ved brandadvarsel eller brandalarm fra komfurvagten. |
| **Efterventilation** | `binary_sensor` | Emhætten ventilerer efter madlavningen. |
| **Forbundet** | `binary_sensor` | Om Home Assistant er forbundet til emhætten lige nu. |

Slået fra som standard, fordi ikke alle Safera-sensorer har dem: lysstyrke (lux), CO₂,
TVOC, VOC (UBA), partikelindeks, lydniveau og lydtop, komfureffekt, batteri, spjæld åbent,
AUX 1–3, signalstyrke og de rå fejl- og statuskoder. Slå dem til, som din emhætte melder,
på enhedssiden.

## Eksempler

**Skru op for blæseren, når emhætten ser madlavning:**

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.roros_hetta_madlavningsaktivitet   # dit id
    above: 40
actions:
  - action: fan.set_percentage
    target:
      entity_id: fan.roros_hetta                         # dit id
    data:
      percentage: 75
```

**Påmind mig om at rense fedtfilteret:**

```yaml
triggers:
  - trigger: numeric_state
    entity_id: sensor.roros_hetta_filter_snavsgrad
    above: 90
actions:
  - action: notify.mobile_app_din_telefon
    data:
      title: Emhætte
      message: Tid til at rense fedtfilteret – tryk derefter "Filter rengjort".
```

**Advar alle ved brandadvarsel:**

```yaml
triggers:
  - trigger: state
    entity_id: binary_sensor.roros_hetta_brandadvarsel
    to: "on"
actions:
  - action: notify.notify
    data:
      message: Komfurvagten melder brandadvarsel i køkkenet!
```

**Køkkenscene:** læg emhættens lys i en scene med en lysstyrke – det går til nærmeste trin.

## Sådan virker det

<img src="docs/images/how-it-works.png" alt="Emhætte – Bluetooth LE – adapter eller ESPHome-proxy – Home Assistant" width="100%">

- Emhætten annoncerer Safera-tjenesten `0000F00D-1212-EFDE-1523-785FEF13D123`, og det er
  sådan, Home Assistant finder den.
- Emhætten svarer kun **parrede** enheder: integrationen parrer (bonder) én gang, mens
  OK-knappen på sensoren holder parringsvinduet åbent. Som med en telefon starter emhætten
  selv parringen: på en lokal adapter gør integrationen BlueZ parrbar og svarer med sin egen
  kortvarige parringsagent (kun for emhætten og kun under parringen); en ESPHome-proxy
  parrer selv.
- Integrationen holder **én forbindelse åben** og sender keep-alive hvert 60. sekund, som
  appen. Ryger forbindelsen, genopretter den den selv (efter 5 sekunder, derefter
  gradvist op til 5 minutter).
- **Hen over en genstart af Home Assistant** bliver en lokal adapters forbindelse åben: den
  ejes af BlueZ, som kører uden for Home Assistant. Før stop beder integrationen emhætten
  vente 10 minutter på næste keep-alive i stedet for 2. En ESPHome-proxy lukker sine
  forbindelser, når Home Assistant stopper, så dér skal der stadig trykkes OK.
- **Live-data** kommer som notifikationer på `…BEEF…` – sensorværdier, blæser- og
  lystrin, automatikken, filteret og eventuelle fejl.
- **Kommandoer** skrives til `…BABE…` som to little-endian 32-bit-tal: kommandoen og dens
  værdi.
- **Konfigurationen** på `…DCBA…` læses én gang pr. forbindelse for antallet af blæser- og
  lystrin.

| Kommando | Kode | Værdi |
| --- | --- | --- |
| Keep-alive | `0x1002` | `120` (sekunder) |
| Blæsertrin | `0x2001` | `0` = sluk, `1`…`n` |
| Automatisk blæser | `0x2004` | `0` / `1` |
| Lystrin | `0x2005` | `0` = sluk, `1`…`n` |
| Lysfarve | `0x2007` | `0`…`255` |
| Automatisk lys | `0x2008` | `0` / `1` |
| Filter rengjort | `0x2009` | `0` |

Afkodningen ligger i [`protocol.py`](custom_components/roros_hetta/protocol.py), uden
Home Assistant og med sine egne tests.

## Kendte begrænsninger

- **Én forbindelse ad gangen.** Mens Home Assistant er forbundet, kan Safera-appen ikke
  forbinde – brug kontakten *Bluetooth-forbindelse*. Emhætten kan også være optaget i op til
  10 minutter, efter at Home Assistant er stoppet.
- Kun det, appen selv bruger, styres. Firmwaren kender også trinløs lysstyrke, rå
  motorhastighed og en boost-funktion, men appen sender dem aldrig, så deres værdier er
  ukendte, og de er udeladt.
- Lysfarven vises som 0–100 %, fordi emhætten ikke melder en farvetemperatur i kelvin.
- Saferas luftkvalitetssensorer bruger et andet dataformat og understøttes endnu ikke.
- Emhættens indstillinger (automatikkens grænser, efterventilationstid, PIN-lås …) ændres
  i Safera-appen.

## Fejlfinding

- **Emhætten bliver ikke fundet:** tjek at den har strøm, at Safera-appen er lukket, og at
  en adapter eller ESPHome-proxy med **aktive** forbindelser er inden for rækkevidde. I
  ESPHome: `bluetooth_proxy: active: true`.
- **Forbundet, men ingen værdier ("Pairing needed"):** emhætten svarer kun parrede
  enheder. Tryk på OK-knappen på sensoren og derefter **Par med emhætten** inden for 3
  minutter. Hvis emhættens *Sensorlås* blokerer nye Bluetooth-forbindelser, så slå den fra
  i Safera-appen først.
- **Utilgængelig eller "Kunne ikke sende kommandoen":** telefon-appen kan være forbundet,
  eller kontakten *Bluetooth-forbindelse* er slukket. Kontaktens attribut `last_error`
  viser, hvorfor seneste forsøg fejlede.
- **Forkerte værdier:** hent diagnostikken (se nedenfor) og opret en
  [emhætte-rapport](https://github.com/Dinnsen/ha-roros-hetta/issues/new?template=hood_report.yml).
- **Debuglog:** gå til integrationen og vælg **Aktivér fejlfindingslogning**. Gentag
  problemet, og slå det fra igen for at hente loggen.
- **Diagnostik:** vælg **⋮ → Download diagnostik** på enheden. Den indeholder de rå data
  fra emhætten, de afkodede værdier og forbindelsens tilstand – intet personligt.

## Fjern integrationen

1. Gå til **Indstillinger → Enheder og tjenester → Røros Hetta (Safera)** og vælg **⋮ → Slet**.
   Bluetooth-forbindelsen lukkes, og telefon-appen kan forbinde igen.
2. Installeret med Marketplace: åbn **Røros Hetta** der og vælg **⋮ → Fjern**. Manuelt: slet
   mappen `config/custom_components/roros_hetta`.
3. Genstart Home Assistant.

## Privatliv

Alt bliver hjemme: integrationen taler kun med emhætten via Bluetooth og sender intet til
internettet, til Røros Hetta eller til Safera.

## Støt

Kan du lide integrationen, kan du [købe mig en kop kaffe](https://buymeacoffee.com/dinnsen).

## Licens

[MIT](LICENSE). Røros Hetta og Safera er varemærker tilhørende deres ejere; projektet er
ikke tilknyttet dem, og navnene bruges kun til at sige, hvad det virker med.
