# ABB Egon — Home Assistant integrácia

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/VladinoUs/abb_egon)
[![GitHub release](https://img.shields.io/github/v/release/VladinoUs/abb_egon?label=version&color=blue)](https://github.com/VladinoUs/abb_egon/releases/latest)
![License](https://img.shields.io/badge/license-MIT-green)

Jazykové verzie: [Slovenčina](README.md) | [English](README.en.md) | [Deutsch](README.de.md) | [Magyar](README.hu.md) | [Polski](README.pl.md)

Vlastná integrácia pre Home Assistant pre inteligentný elektroinštalačný systém **ABB Egon**. Integrácia komunikuje priamo s lokálnym HTTP/XML API komunikačného modulu ABB Egon bez cloudu a bez služieb tretích strán.

---

## Prehľad

Táto integrácia umožňuje pripojiť ABB Egon do Home Assistanta cez lokálnu sieť alebo cez externý prístup, ak je zariadenie dostupné cez presmerovanie portov. Konfigurácia prebieha cez natívny Home Assistant config flow, takže nie je potrebné upravovať `configuration.yaml`.

### Hlavné vlastnosti

- Lokálna komunikácia cez HTTP/XML API bez cloudu.
- Konfigurácia cez Home Assistant UI.
- Automatické prihlásenie a obnova relácie.
- Nastaviteľný interval obnovovania cez Options flow.
- Automatické načítanie dostupných prvkov zo zariadenia.
- Podpora viacerých typov entít.
- Viacjazyčné používateľské rozhranie.

---

## Novinky vo verzii 0.1.4

Táto verzia optimalizuje čítanie stavov z komunikačného modulu ABB Ego-n a obnovu autorizácie.

- **Automatický výber WEB skupiny:** pri výbere konkrétnych entít integrácia použije najmenšiu skupinu obsahujúcu všetky požadované stavové elementy. Členstvo zisťuje z konfigurácie ABB, nie z obsahu odpovedí na čítanie stavov.
- **Hromadné čítanie:** ak sú vybrané všetky entity (žiadna položka nie je zaškrtnutá), neexistuje spoločná skupina alebo element nemá priradenú skupinu, použije sa `group=0`. Pri neúplnej alebo neplatnej odpovedi sú k dispozícii náhradné skupinové čítania.
- **Neaktívne WEB skupiny:** integrácia môže použiť aj skupinu s `enabled="no"`, ak ju komunikačný modul sprístupňuje na čítanie.
- **Obnova autorizácie:** odpoveď `No authorization.` sa rozpozná aj pri HTTP 200. Čítanie sa po obnovení relácie zopakuje najviac raz; ovládacie príkazy sa automaticky neopakujú.
- **42 automatizovaných testov:** pokrývajú aj výber skupín, náhradné čítanie a obnovu relácie.

Na reálnom ABB Ego-n boli overené skupiny s 50, 13 a 2 elementmi, čítanie nepriradených elementov a automatická obnova po odpojení siete testovacieho Home Assistanta bez jeho reštartu. Priemerné časy pravidelného čítania boli približne 5,6 s, 1,6 s a 0,6 s (skrátenie približne o 71 % a 89 % oproti hromadnému čítaniu). Výsledky závisia od modulu, konfigurácie a súbežnej komunikácie.

Logika ovládania zostáva zachovaná. Pri súbehu čítania a ovládania môže dôjsť k oneskoreniu; pri veľmi rýchlom prepínaní môže potvrdenie dočasne vychádzať z predchádzajúceho stavu. ACT tlačidlá nemajú trvalý stav a ich `???` nie je samo osebe chybou.

### Aktualizácia z predchádzajúcej verzie

Pred aktualizáciou odporúčame vytvoriť zálohu Home Assistanta. V HACS nainštaluj novú verziu a následne reštartuj Home Assistant. Pri manuálnej inštalácii nahraď súbory integrácie súbormi z vydania 0.1.4 a reštartuj Home Assistant. Existujúcu integráciu nie je potrebné odstraňovať ani opätovne pridávať.

Globálny interval obnovovania a výber entít zostávajú nezmenené. Individuálne intervaly jednotlivých entít zatiaľ nie sú súčasťou tejto verzie.

---

## Novinky vo verzii 0.1.3

Táto verzia sa zameriava na spoľahlivosť komunikácie a správne spracovanie stavov zariadení.

- **Automatická obnova komunikácie:** po výpadku siete, napájania komunikačného modulu alebo strate platnej relácie sa integrácia pokúsi obnoviť prihlásenie a načítavanie stavov bez manuálneho reštartu Home Assistanta.
- **Bezpečnejšie opakovanie požiadaviek:** pri neplatnej relácii alebo chýbajúcich očakávaných stavoch je opakovanie načítania po obnovení relácie obmedzené. Ovládacie príkazy sa automaticky neopakujú, aby sa predišlo ich duplicitnému vykonaniu.
- **Číselné snímače:** neplatné hodnoty (napríklad `???`) pri snímačoch teploty a intenzity osvetlenia sa spracujú ako neznámy stav (`unknown`) namiesto programovej chyby. Platné číselné hodnoty vrátane nuly a záporných teplôt zostávajú zachované.
- **Spínače a stmievateľné svetlá:** neznámy stav sa už nesprávne nezobrazuje ako vypnutý. Po prijatí platnej hodnoty sa stav automaticky obnoví.
- **Automatizované testovanie:** 28 testov pokrýva obnovu komunikácie, spracovanie hodnôt snímačov a stavy spínačov a stmievačov. GitHub Actions spúšťa testy a kontrolu syntaxe Pythonu pri commitoch a pull requestoch, popri kontrolách HACS a Hassfest.

Obnova komunikácie bola overená na reálnom systéme ABB Ego-n po odpojení ethernetového kábla aj po výpadku napájania. Oprava neplatných teplôt a neznámych stavov stmievačov bola overená aj v reálnej prevádzke. Spracovanie neznámych stavov spínačov bolo overené automatizovanými testami.

> **Poznámka:** Hodnota `???` v odpovedi ABB nemusí znamenať stratu relácie. Môže ísť o dočasne nedostupný údaj, problém v inštalácii ABB alebo prvok bez trvalého stavu. Integrácia nemôže opraviť hardvérovú poruchu ani overiť fyzikálnu správnosť platnej číselnej hodnoty.


---

## O ABB Ego-n

Inteligentný systém domovej elektroinštalácie **ABB Ego-n** bol na trhu dostupný od roku 2007 a ABB ho prezentovalo ako prístupné riešenie pre novostavby aj rekonštrukcie.

Vývoj a distribúcia systému boli v roku **2017** ukončené a podľa IQinstalace táto spoločnosť následne prevzala servis, technickú podporu aj dodávky nových dielov pre tento systém.

Náhradné diely, servis a technickú podporu je možné nájsť napríklad tu:
- [iqinstalace.cz/elektroinstalace](http://iqinstalace.cz/elektroinstalace/)
- [viktorstrouhal@seznam.cz](mailto:viktorstrouhal@seznam.cz)

---

## Podporované platformy

Integrácia aktuálne podporuje tieto entity:

- `sensor`
- `switch`
- `light`
- `cover`
- `number`
- `button`

Presný počet vytvorených entít závisí od konfigurácie a typov prvkov dostupných v konkrétnej ABB Egon inštalácii.

---

## Inštalácia cez HACS

Ak používaš HACS, môžeš integráciu pridať ako vlastný repozitár:

1. Otvor **HACS**.
2. Choď do **Integrations**.
3. Otvor menu cez tri bodky a vyber **Custom repositories**.
4. Pridaj URL repozitára:
   `https://github.com/VladinoUs/abb_egon`
5. Ako typ repozitára vyber **Integration**.
6. Nainštaluj integráciu.
7. Reštartuj Home Assistant.

---

## Manuálna inštalácia

Ak HACS nepoužívaš, skopíruj priečinok integrácie ručne:

1. Stiahni tento repozitár z GitHubu.
2. Skopíruj priečinok:

```text
custom_components/abb_egon
```

do svojho Home Assistant priečinka:

```text
/config/custom_components/abb_egon
```

3. Reštartuj Home Assistant.

---

## Konfigurácia

Po reštarte Home Assistanta:

1. Otvor **Settings** → **Devices & Services**.
2. Klikni na **Add Integration**.
3. Vyhľadaj **ABB Egon**.
4. Zadaj prístupové údaje k ABB Egon modulu.

### Lokálny prístup v sieti

```text
Host: 192.168.1.XXX
Port: 80
```

Použi lokálnu IP adresu komunikačného modulu ABB Egon vo svojej domácej sieti.

### Externý prístup cez presmerovanie portov

Ak pristupuješ k ABB Egon zvonka cez router a NAT/Port Mapping, zadaj verejnú IP adresu alebo hostname a externý port nastavený v routeri:

```text
Host: tvoja-verejna-ip-alebo-domena.sk
Port: 8888
```

### Predvolené prihlasovacie údaje

Ak si ich v ABB Egon systéme nemenil, integrácia štandardne počíta s týmito hodnotami:

```text
Používateľ: ABB
Heslo: egon
```

---

## Nastavenia

Integrácia podporuje používateľské nastavenia prostredníctvom Options flow.

V nastaveniach integrácie je možné meniť:

- interval obnovovania dát (`scan_interval`),
- výber entít (`selected_elements`).

Po zmene nastavení sa integrácia automaticky znovu načíta, aby sa nové hodnoty prejavili bez potreby manuálneho reštartu Home Assistanta.

### Interval obnovovania dát

Interval obnovovania určuje, ako často Home Assistant načítava aktuálne stavy z komunikačného modulu ABB Ego-n.

Kratší interval umožňuje rýchlejšiu aktualizáciu stavov, ale môže zvýšiť počet komunikačných požiadaviek a zaťaženie komunikačného modulu.

### Výber entít

- Ak nie je zaškrtnutá žiadna entita, integrácia používa a obnovuje všetky dostupné entity.
- Ak je zaškrtnutá jedna alebo viac entít, integrácia v Home Assistante používa a obnovuje iba vybrané entity.
- Zrušením výberu všetkých entít sa opäť sprístupnia všetky dostupné entity.

### Odporúčaná konfigurácia komunikačného modulu ABB Ego-n

Pre efektívnejšiu komunikáciu odporúčame:

1. Otvor konfiguračný program ABB Ego-n.
2. Prejdi do záložky WEB.
3. Vytvor samostatnú skupinu, napríklad `HomeAssistant`.
4. Priraď do nej všetky prvky, ktoré chceš používať v Home Assistante.
5. Zapíš konfiguráciu do pamäte komunikačného modulu.
6. Vyber požadované entity v nastaveniach integrácie Home Assistant.

Vytvorenie samostatnej WEB skupiny nie je povinné. Od verzie 0.1.4 integrácia automaticky vyhľadá najmenšiu spoločnú skupinu podľa členstva v konfigurácii ABB. Pri výbere entít bez spoločnej skupiny alebo bez priradenia použije hromadné čítanie `group=0`. Ak odpoveď neobsahuje požadované stavy, môže použiť náhradné čítania.

Jedna spoločná skupina s čo najmenším počtom nepotrebných prvkov môže výrazne skrátiť čítanie. Skupina nemusí byť aktívna vo WEB konfigurácii, pokiaľ ju modul sprístupňuje na čítanie. Nevybrané elementy z odpovede sa odfiltrujú; bezstavové ACT tlačidlá nemusia byť členmi spoločnej skupiny na čítanie stavov. Po zmene WEB konfigurácie znovu načítaj integráciu, aby získala aktuálne členstvo.

> **Upozornenie:** Pri výbere konkrétnych entít sa nevybrané entity odstránia z registra entít Home Assistanta. Pri ich opätovnom pridaní môžu byť individuálne nastavenia stratené.

---

## Bezpečnosť

> ⚠️ **Dôležité upozornenie:** Ak vystavíš ABB Egon priamo na verejný internet cez HTTP, komunikácia nie je šifrovaná. Prihlasovacie údaje aj prevádzka môžu byť zachytené.

Odporúčané riešenia:
- použiť **VPN**,
- obmedziť prístup cez **firewall pravidlá**,
- povoliť prístup iba z vybraných IP adries,
- nevystavovať zariadenie priamo na internet bez dodatočného zabezpečenia.

---

## O projekte

Tento projekt vznikol ako komunitná integrácia pre používateľov systému ABB Egon, ktorí chcú svoje zariadenia ovládať a monitorovať cez Home Assistant. Integrácia používa lokálnu komunikáciu a nevyžaduje cloudové služby ani externé účty.

---

## Dôležité informácie

- Toto nie je oficiálny produkt spoločnosti ABB.
- Projekt nie je oficiálne podporovaný spoločnosťou ABB.
- Používanie je na vlastné riziko.
- Funkčnosť môže závisieť od konkrétnej verzie komunikačného modulu alebo od spôsobu nasadenia ABB Egon v danej inštalácii.

---

## Podpora projektu

Tento projekt je bezplatný a open source. Ak ti ušetril čas alebo zlepšil tvoju smart domácnosť, môžeš podporiť ďalší vývoj malým príspevkom:

☕ **Pozvi ma na kávu cez Revolut:**  
[https://revolut.me/sdaddy](https://revolut.me/sdaddy)

![Revolut QR](https://raw.githubusercontent.com/VladinoUs/abb_egon/main/revolut_qr.png)

---

## Licencia

Tento projekt je distribuovaný pod licenciou **MIT**.
