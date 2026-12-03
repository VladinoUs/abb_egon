# ABB Egon — Home Assistant integráció

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/VladinoUs/abb_egon)
[![GitHub release](https://img.shields.io/github/v/release/VladinoUs/abb_egon?label=version&color=blue)](https://github.com/VladinoUs/abb_egon/releases/latest)
![License](https://img.shields.io/badge/license-MIT-green)

Egy egyedi Home Assistant integráció a **ABB Egon** intelligens elektromos rendszerekhez. Az integráció közvetlenül a helyi HTTP/XML API-val kommunikál az ABB Egon kommunikációs modulján keresztül, felhőszolgáltatások és külső szolgáltatók nélkül.

---

## Áttekintés

Ez az integráció lehetővé teszi az ABB Egon Home Assistant rendszerhez való csatlakoztatását helyi hálózaton keresztül, vagy külső elérésen át, ha az eszköz porttovábbítással elérhető. A konfiguráció a natív Home Assistant config flow segítségével történik, ezért nincs szükség a `configuration.yaml` módosítására.

### Fő jellemzők

- Helyi HTTP/XML API kommunikáció felhő nélkül.
- Konfiguráció a Home Assistant felületén keresztül.
- Automatikus bejelentkezés és munkamenet-frissítés.
- Állítható lekérdezési időköz az Options flow segítségével.
- A rendelkezésre álló elemek automatikus felismerése.
- Többféle entitástípus támogatása.
- Többnyelvű felhasználói felület.

---

## A 0.1.4-es verzió újdonságai

Ez a verzió az ABB Ego-n kommunikációs modul állapotlekérdezését és a munkamenet megújítását optimalizálja.

- **Automatikus WEB-csoportválasztás:** Meghatározott entitások kiválasztásakor az integráció a legkisebb olyan csoportot használja, amely az összes szükséges, állapottal rendelkező elemet tartalmazza. A csoporttagságot az ABB konfigurációjából olvassa ki, nem az állapotválaszokból következtet rá.
- **Teljes lekérdezés:** Ha minden entitás használatban van (egy jelölőnégyzet sincs bejelölve), nincs közös csoport, vagy egy elem nem tartozik csoporthoz, az integráció a `group=0` lekérdezést használja. Hiányos vagy érvénytelen válasz esetén további tartalék csoportlekérdezések lehetségesek.
- **Inaktív WEB-csoportok:** Az `enabled="no"` beállítású csoport is használható, ha a kommunikációs modul engedélyezi a kiolvasását.
- **Munkamenet megújítása:** A `No authorization.` válasz HTTP 200 esetén is felismerhető. A munkamenet megújítása után az olvasási kérés legfeljebb egyszer ismétlődik meg; a vezérlőparancsokat az integráció nem küldi újra automatikusan.
- **42 automatizált teszt:** A csoportválasztást, a tartalék lekérdezéseket és a munkamenet megújítását is lefedik.

Valós ABB Ego-n rendszeren ellenőriztük az 50, 13 és 2 elemet tartalmazó csoportok, valamint a csoporthoz nem rendelt elemek lekérdezését és a teszt Home Assistant hálózati kapcsolatának megszakítása utáni automatikus helyreállítást újraindítás nélkül. Az átlagos rendszeres lekérdezési idő körülbelül 5,6 s, 1,6 s és 0,6 s volt (mintegy 71%-kal, illetve 89%-kal rövidebb a teljes lekérdezéshez képest). Az eredmény a modultól, a konfigurációtól és a párhuzamos kommunikációtól függ.

A korábbi vezérlési logika változatlan. A párhuzamos állapotlekérdezés továbbra is késleltetheti a parancsokat; nagyon gyors kapcsolgatáskor a visszaigazolás átmenetileg korábbi állapoton alapulhat. Az ACT gomboknak nincs tartós állapotuk, így a `???` érték önmagában nem hiba.

### Frissítés korábbi verzióról

Frissítés előtt ajánlott biztonsági mentést készíteni a Home Assistantról. Telepítsd az új verziót a HACS-on keresztül, majd indítsd újra a Home Assistantot. Kézi telepítés esetén cseréld le az integráció fájljait a 0.1.4-as kiadás fájljaira, majd indítsd újra a Home Assistantot. A meglévő integrációt nem szükséges eltávolítani és újra hozzáadni.

A globális lekérdezési időköz és az entitások kiválasztása változatlan marad. Az entitásonként beállítható egyéni lekérdezési időközök még nem részei ennek a verziónak.

---

## A 0.1.3-as verzió újdonságai

Ez a verzió a kommunikáció megbízhatóságára és az eszközállapotok helyes kezelésére összpontosít.

- **A kommunikáció automatikus helyreállítása:** hálózati kiesés, a kommunikációs modul áramellátásának megszakadása vagy az érvényes munkamenet elvesztése után az integráció megpróbálja megújítani a munkamenetet és folytatni az állapotok lekérdezését a Home Assistant kézi újraindítása nélkül.
- **Biztonságosabb újrapróbálkozás:** érvénytelen munkamenet vagy a várt állapotok hiánya esetén a munkamenet megújítása után az állapotlekérdezések ismétlése korlátozott. A vezérlőparancsokat az integráció nem küldi el automatikusan újra, így elkerülhető a kétszeri végrehajtás.
- **Numerikus érzékelők:** a hőmérséklet- és megvilágításérzékelők érvénytelen értékei (például `???`) programhiba helyett ismeretlen állapotként (`unknown`) jelennek meg. Az érvényes számértékek, köztük a nulla és a negatív hőmérsékletek, változatlanul megmaradnak.
- **Kapcsolók és szabályozható fényerejű lámpák:** az ismeretlen állapotok többé nem jelennek meg tévesen kikapcsolt állapotként. Érvényes érték érkezésekor az állapot automatikusan frissül.
- **Automatizált tesztelés:** 28 teszt ellenőrzi a kommunikáció helyreállítását, az érzékelőértékeket, valamint a kapcsolók és fényerő-szabályozók állapotait. A GitHub Actions push és pull request eseményeknél futtatja a teszteket és a Python-szintaxis ellenőrzését a HACS- és Hassfest-ellenőrzések mellett.

A kommunikáció helyreállítását valós ABB Ego-n rendszeren ellenőriztük az Ethernet-kábel kihúzása és a modul áramellátásának megszakítása után. Az érvénytelen hőmérsékletértékek és a fényerő-szabályozók ismeretlen állapotainak kezelését valós működés közben is ellenőriztük. A kapcsolók ismeretlen állapotainak kezelését automatizált tesztekkel ellenőriztük.

> **Megjegyzés:** Az ABB válaszában szereplő `???` érték nem feltétlenül jelenti a munkamenet elvesztését. Jelezhet átmenetileg nem elérhető adatot, az ABB rendszer hibáját vagy állandó állapot nélküli elemet is. Az integráció nem tud hardverhibát javítani, illetve egy érvényes számérték fizikai pontosságát ellenőrizni.


---

## Az ABB Ego-n rendszerről

Az **ABB Ego-n** otthoni elektromos rendszer 2007-ben jelent meg a piacon, és az ABB megfizethető megoldásként mutatta be új építésű és felújítási projektekhez egyaránt.

A rendszer fejlesztését és forgalmazását **2017**-ben megszüntették, és az IQinstalace tájékoztatása szerint ez a cég vette át a szervizt, a műszaki támogatást és az alkatrészellátást.

Pótalkatrészek, szerviz és műszaki támogatás itt található:
- [iqinstalace.cz/elektroinstalace](http://iqinstalace.cz/elektroinstalace/)
- [viktorstrouhal@seznam.cz](mailto:viktorstrouhal@seznam.cz)

---

## Támogatott platformok

Az integráció jelenleg ezeket az entitásokat támogatja:

- `sensor`
- `switch`
- `light`
- `cover`
- `number`
- `button`

A létrehozott entitások pontos száma a konfigurációtól és az adott ABB Egon telepítésben elérhető elemek típusától függ.

---

## Telepítés HACS-on keresztül

Ha HACS-ot használsz, az integrációt egyedi tárolóként is hozzáadhatod:

1. Nyisd meg a **HACS**-ot.
2. Lépj az **Integrations** részhez.
3. Nyisd meg a hárompontos menüt, és válaszd a **Custom repositories** opciót.
4. Add hozzá a tároló URL-jét:
   `https://github.com/VladinoUs/abb_egon`
5. Típusnak válaszd az **Integration**-t.
6. Telepítsd az integrációt.
7. Indítsd újra a Home Assistantot.

---

## Kézi telepítés

Ha nem használsz HACS-ot, másold át az integráció mappáját kézzel:

1. Töltsd le ezt a repozitóriumot a GitHubról.
2. Másold a következő mappát:

```text
custom_components/abb_egon
```

a Home Assistant mappádba:

```text
/config/custom_components/abb_egon
```

3. Indítsd újra a Home Assistantot.

---

## Konfiguráció

A Home Assistant újraindítása után:

1. Nyisd meg a **Settings** → **Devices & Services** menüpontot.
2. Kattints az **Add Integration** gombra.
3. Keresd meg az **ABB Egon** integrációt.
4. Add meg az ABB Egon modul hozzáférési adatait.

### Helyi hálózati elérés

```text
Host: 192.168.1.XXX
Port: 80
```

Használd az ABB Egon kommunikációs modul helyi IP-címét a saját otthoni hálózatodban.

### Külső elérés porttovábbítással

Ha az ABB Egont kívülről, routeren és NAT/port mappingen keresztül éred el, add meg a nyilvános IP-címet vagy hostnevet, valamint a routerben beállított külső portot:

```text
Host: nyilvanos-ip-vagy-domain.hu
Port: 8888
```

### Alapértelmezett bejelentkezési adatok

Ha ezeket nem változtattad meg az ABB Egon rendszerben, az integráció alapértelmezés szerint ezt használja:

```text
Felhasználónév: ABB
Jelszó: egon
```

---

## Beállítások

Az integráció támogatja a felhasználói beállításokat az Options flow segítségével.

A következő beállítások módosíthatók:

- lekérdezési időköz (`scan_interval`),
- entitások kiválasztása (`selected_elements`).

A beállítások módosítása után az integráció automatikusan újratöltődik, így az új értékek a Home Assistant kézi újraindítása nélkül érvénybe lépnek.

### Lekérdezési időköz

A lekérdezési időköz meghatározza, hogy a Home Assistant milyen gyakran olvassa ki az aktuális állapotokat az ABB Ego-n kommunikációs modulból.

A rövidebb időköz gyorsabb állapotfrissítést tesz lehetővé, de növelheti a kommunikációs kérések számát és a kommunikációs modul terhelését.

### Entitások kiválasztása

- Ha egyetlen entitás sincs kiválasztva, az integráció az összes elérhető entitást használja és frissíti.
- Ha egy vagy több entitás ki van választva, a Home Assistantban csak a kiválasztott entitások lesznek használva és frissítve.
- Az összes kijelölés megszüntetésével ismét minden elérhető entitás hozzáférhetővé válik.

### Az ABB Ego-n kommunikációs modul ajánlott konfigurációja

A hatékonyabb kommunikáció érdekében a következő konfiguráció ajánlott:

1. Nyisd meg az ABB Ego-n konfigurációs programot.
2. Lépj a WEB lapra.
3. Hozz létre egy külön csoportot, például `HomeAssistant` néven.
4. Rendeld ehhez a csoporthoz az összes olyan elemet, amelyet a Home Assistantban használni szeretnél.
5. Írd a konfigurációt a kommunikációs modul memóriájába.
6. Válaszd ki a kívánt entitásokat a Home Assistant integráció beállításaiban.

Külön WEB-csoport létrehozása nem kötelező. A 0.1.4-es verziótól az integráció az ABB konfigurációja alapján automatikusan kiválasztja a legkisebb közös csoportot. Közös csoport vagy csoporttagság hiányában a teljes `group=0` lekérdezést használja. Ha a szükséges állapotok hiányoznak, további tartalék lekérdezéseket végezhet.

A lehető legkevesebb felesleges elemet tartalmazó közös csoport jelentősen lerövidítheti a lekérdezést. A csoportnak nem kell aktívnak lennie a WEB-konfigurációban, ha a modul engedélyezi a kiolvasását. A nem kiválasztott elemeket az integráció kiszűri a válaszokból; az állapot nélküli ACT gomboknak nem kell a közös állapotlekérdezési csoporthoz tartozniuk. A WEB-konfiguráció módosítása után töltsd újra az integrációt az aktuális csoporttagság betöltéséhez.

> **Figyelem:** Egyes entitások kiválasztásakor a nem kiválasztott entitások törlődnek a Home Assistant entitásnyilvántartásából. Újbóli hozzáadásukkor az egyéni beállításaik elveszhetnek.

---

## Biztonság

> ⚠️ **Fontos:** Ha az ABB Egon közvetlenül, HTTP-n keresztül elérhető a nyilvános interneten, a kommunikáció nem titkosított. A bejelentkezési adatok és a forgalom elfoghatók.

Ajánlott intézkedések:
- használj **VPN-t**,
- korlátozd a hozzáférést **tűzfalszabályokkal**,
- csak kiválasztott IP-címeket engedélyezz,
- ne tedd ki az eszközt közvetlenül az internetre további védelem nélkül.

---

## A projektről

Ez a projekt egy közösségi integráció azoknak az ABB Egon felhasználóknak, akik Home Assistant segítségével szeretnék vezérelni és felügyelni eszközeiket. Csak helyi kommunikációt használ, és nem igényel felhőszolgáltatásokat vagy külső fiókokat.

---

## Fontos információk

- Ez nem hivatalos ABB termék.
- A projektet az ABB nem támogatja hivatalosan.
- Használata saját felelősségre történik.
- A működés függhet a kommunikációs modul konkrét verziójától vagy az ABB Egon telepítés módjától.

---

## A projekt támogatása

Ez a projekt ingyenes és nyílt forráskódú. Ha időt spórolt neked vagy javította az okosotthonodat, támogathatod a további fejlesztést egy kisebb hozzájárulással:

☕ **Hívj meg egy kávéra Revoluton keresztül:**  
[https://revolut.me/sdaddy](https://revolut.me/sdaddy)

![Revolut QR](https://raw.githubusercontent.com/VladinoUs/abb_egon/main/revolut_qr.png)

---

## Licenc

Ez a projekt **MIT** licenc alatt érhető el.
