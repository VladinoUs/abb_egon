# ABB Egon — integracja Home Assistant

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-orange.svg)](https://github.com/VladinoUs/abb_egon)
[![GitHub release](https://img.shields.io/github/v/release/VladinoUs/abb_egon?label=version&color=blue)](https://github.com/VladinoUs/abb_egon/releases/latest)
![License](https://img.shields.io/badge/license-MIT-green)

Niestandardowa integracja Home Assistant dla inteligentnego systemu instalacji elektrycznej **ABB Egon**. Integracja komunikuje się bezpośrednio z lokalnym API HTTP/XML modułu komunikacyjnego ABB Egon, bez chmury i bez usług stron trzecich.

---

## Przegląd

Ta integracja umożliwia podłączenie ABB Egon do Home Assistant przez lokalną sieć lub przez dostęp zewnętrzny, jeśli urządzenie jest dostępne poprzez przekierowanie portów. Konfiguracja odbywa się przez natywny Home Assistant config flow, więc nie ma potrzeby edytowania pliku `configuration.yaml`.

### Najważniejsze funkcje

- Lokalna komunikacja HTTP/XML bez chmury.
- Konfiguracja przez interfejs Home Assistant.
- Automatyczne logowanie i odnawianie sesji.
- Regulowany interwał odpytywania w Options flow.
- Automatyczne wykrywanie dostępnych elementów urządzenia.
- Obsługa wielu typów encji.
- Wielojęzyczny interfejs użytkownika.

---

## Nowości w wersji 0.1.4

Ta wersja optymalizuje odczyt stanów i odnawianie sesji modułu komunikacyjnego ABB Ego-n.

- **Automatyczny wybór grupy WEB:** po wybraniu określonych encji integracja korzysta z najmniejszej grupy zawierającej wszystkie wymagane elementy posiadające stan. Przynależność do grup jest odczytywana z konfiguracji ABB, a nie ustalana na podstawie odpowiedzi ze stanami.
- **Pełny odczyt:** jeśli używane są wszystkie encje (żadne pole nie jest zaznaczone), brak wspólnej grupy lub element nie należy do żadnej grupy, integracja używa `group=0`. W przypadku niepełnej lub nieprawidłowej odpowiedzi może wykonać dodatkowe odczyty grupowe.
- **Nieaktywne grupy WEB:** grupa z `enabled="no"` również może być używana, jeśli moduł komunikacyjny pozwala na jej odczyt.
- **Odnawianie sesji:** odpowiedź `No authorization.` jest rozpoznawana również przy HTTP 200. Odczyt po odnowieniu sesji jest ponawiany najwyżej raz; polecenia sterujące nie są automatycznie powtarzane.
- **42 testy automatyczne:** obejmują także wybór grup, odczyty awaryjne i odnawianie sesji.

Na rzeczywistym systemie ABB Ego-n zweryfikowano grupy z 50, 13 i 2 elementami, elementy bez przypisanej grupy oraz automatyczne przywrócenie komunikacji po odłączeniu testowego Home Assistant od sieci bez jego restartu. Średni czas regularnego odczytu wynosił około 5,6 s, 1,6 s i 0,6 s (o około 71% i 89% krócej niż pełny odczyt). Wyniki zależą od modułu, konfiguracji i równoległej komunikacji.

Dotychczasowa logika sterowania pozostaje bez zmian. Równoległy odczyt może nadal opóźniać polecenia; przy bardzo szybkim przełączaniu potwierdzenie może tymczasowo opierać się na poprzednim stanie. Przyciski ACT nie mają trwałego stanu, a ich wartość `???` sama w sobie nie jest błędem.

### Aktualizacja z wcześniejszej wersji

Przed aktualizacją zalecamy utworzenie kopii zapasowej Home Assistant. Zainstaluj nową wersję przez HACS, a następnie uruchom ponownie Home Assistant. W przypadku instalacji ręcznej zastąp pliki integracji plikami z wydania 0.1.4 i uruchom ponownie Home Assistant. Nie ma potrzeby usuwania i ponownego dodawania istniejącej integracji.

Globalny interwał odpytywania oraz wybór encji pozostają bez zmian. Indywidualne interwały odpytywania dla poszczególnych encji nie są jeszcze dostępne w tej wersji.

---

## Nowości w wersji 0.1.3

Ta wersja koncentruje się na niezawodności komunikacji i prawidłowej obsłudze stanów urządzeń.

- **Automatyczne przywracanie komunikacji:** po awarii sieci, przerwie w zasilaniu modułu komunikacyjnego lub utracie ważnej sesji integracja próbuje odnowić sesję i wznowić odpytywanie bez ręcznego restartu Home Assistant.
- **Bezpieczniejsze ponawianie zapytań:** w przypadku nieprawidłowej sesji lub braku oczekiwanych stanów ponawianie odczytu po odnowieniu sesji jest ograniczone. Polecenia sterujące nie są automatycznie wysyłane ponownie, aby uniknąć ich podwójnego wykonania.
- **Czujniki numeryczne:** nieprawidłowe wartości (np. `???`) z czujników temperatury i natężenia oświetlenia są traktowane jako stan nieznany (`unknown`), zamiast powodować błąd programu. Prawidłowe wartości liczbowe, w tym zero i temperatury ujemne, pozostają zachowane.
- **Przełączniki i oświetlenie z regulacją jasności:** nieznane stany nie są już błędnie wyświetlane jako wyłączone. Po otrzymaniu prawidłowej wartości stan jest automatycznie aktualizowany.
- **Testy automatyczne:** 28 testów obejmuje przywracanie komunikacji, wartości czujników oraz stany przełączników i ściemniaczy. GitHub Actions uruchamia testy i sprawdzanie składni Pythona przy operacjach push i pull requestach, oprócz kontroli HACS i Hassfest.

Przywracanie komunikacji zweryfikowano na rzeczywistym systemie ABB Ego-n po odłączeniu przewodu Ethernet i przerwaniu zasilania modułu. Obsługę nieprawidłowych wartości temperatury i nieznanych stanów ściemniaczy sprawdzono również w rzeczywistej pracy. Obsługę nieznanych stanów przełączników zweryfikowano za pomocą testów automatycznych.

> **Uwaga:** Wartość `???` w odpowiedzi ABB nie musi oznaczać utraty sesji. Może wskazywać na chwilowo niedostępne dane, problem w instalacji ABB lub element bez trwałego stanu. Integracja nie może naprawić usterek sprzętowych ani zweryfikować fizycznej poprawności prawidłowej wartości liczbowej.


---

## O ABB Ego-n

Inteligentny system instalacji domowej **ABB Ego-n** został wprowadzony na rynek w 2007 roku, a ABB prezentowało go jako przystępne rozwiązanie dla nowych budynków i modernizacji.

Rozwój i dystrybucja systemu zostały zakończone w **2017** roku, a według IQinstalace ta firma przejęła później serwis, wsparcie techniczne i dostawy części zamiennych do tego systemu.

Części zamienne, serwis i wsparcie techniczne są dostępne tutaj:
- [iqinstalace.cz/elektroinstalace](http://iqinstalace.cz/elektroinstalace/)
- [viktorstrouhal@seznam.cz](mailto:viktorstrouhal@seznam.cz)

---

## Obsługiwane platformy

Integracja obecnie obsługuje te encje:

- `sensor`
- `switch`
- `light`
- `cover`
- `number`
- `button`

Dokładna liczba utworzonych encji zależy od konfiguracji i typów elementów dostępnych w konkretnej instalacji ABB Egon.

---

## Instalacja przez HACS

Jeśli używasz HACS, możesz dodać integrację jako niestandardowe repozytorium:

1. Otwórz **HACS**.
2. Przejdź do **Integrations**.
3. Otwórz menu z trzema kropkami i wybierz **Custom repositories**.
4. Dodaj adres repozytorium:
   `https://github.com/VladinoUs/abb_egon`
5. Jako typ repozytorium wybierz **Integration**.
6. Zainstaluj integrację.
7. Uruchom ponownie Home Assistant.

---

## Instalacja ręczna

Jeśli nie używasz HACS, skopiuj folder integracji ręcznie:

1. Pobierz to repozytorium z GitHub.
2. Skopiuj folder:

```text
custom_components/abb_egon
```

do folderu Home Assistant:

```text
/config/custom_components/abb_egon
```

3. Uruchom ponownie Home Assistant.

---

## Konfiguracja

Po ponownym uruchomieniu Home Assistant:

1. Otwórz **Settings** → **Devices & Services**.
2. Kliknij **Add Integration**.
3. Wyszukaj **ABB Egon**.
4. Wprowadź dane dostępu do modułu ABB Egon.

### Dostęp lokalny w sieci

```text
Host: 192.168.1.XXX
Port: 80
```

Użyj lokalnego adresu IP modułu komunikacyjnego ABB Egon w swojej sieci domowej.

### Dostęp zewnętrzny przez przekierowanie portów

Jeśli łączysz się z ABB Egon z zewnątrz przez router i NAT/port mapping, podaj publiczny adres IP lub nazwę hosta oraz port zewnętrzny ustawiony w routerze:

```text
Host: twoje-publiczne-ip-lub-domena.pl
Port: 8888
```

### Domyślne dane logowania

Jeśli nie zmieniałeś ich w systemie ABB Egon, integracja domyślnie używa tych wartości:

```text
Użytkownik: ABB
Hasło: egon
```

---

## Ustawienia

Integracja obsługuje ustawienia użytkownika poprzez Options flow.

Można zmieniać następujące ustawienia:

- interwał odpytywania (`scan_interval`),
- wybór encji (`selected_elements`).

Po zmianie ustawień integracja zostaje automatycznie przeładowana, aby nowe wartości zaczęły obowiązywać bez konieczności ręcznego ponownego uruchamiania Home Assistant.

### Interwał odpytywania

Interwał odpytywania określa, jak często Home Assistant pobiera aktualne stany z modułu komunikacyjnego ABB Ego-n.

Krótszy interwał umożliwia szybszą aktualizację stanów, ale może zwiększyć liczbę zapytań oraz obciążenie modułu komunikacyjnego.

### Wybór encji

- Jeśli nie zaznaczono żadnej encji, integracja używa i aktualizuje wszystkie dostępne encje.
- Jeśli zaznaczono jedną lub więcej encji, w Home Assistant używane i aktualizowane są tylko wybrane encje.
- Odznaczenie wszystkich encji ponownie udostępnia wszystkie dostępne encje.

### Zalecana konfiguracja modułu komunikacyjnego ABB Ego-n

W celu zapewnienia wydajniejszej komunikacji zalecamy następującą konfigurację:

1. Otwórz program konfiguracyjny ABB Ego-n.
2. Przejdź do zakładki WEB.
3. Utwórz osobną grupę, na przykład `HomeAssistant`.
4. Przypisz do niej wszystkie elementy, których chcesz używać w Home Assistant.
5. Zapisz konfigurację w pamięci modułu komunikacyjnego.
6. Wybierz żądane encje w ustawieniach integracji Home Assistant.

Utworzenie osobnej grupy WEB jest opcjonalne. Od wersji 0.1.4 integracja automatycznie wybiera najmniejszą wspólną grupę na podstawie konfiguracji ABB. Jeśli nie istnieje wspólna grupa lub brak przypisania do grupy, korzysta z pełnego odczytu `group=0`. Jeśli brakuje wymaganych stanów, może wykonać dodatkowe odczyty awaryjne.

Wspólna grupa z możliwie małą liczbą zbędnych elementów może znacznie skrócić odczyt. Grupa nie musi być aktywna w konfiguracji WEB, o ile moduł pozwala na jej odczyt. Niezaznaczone elementy są odfiltrowywane z odpowiedzi; bezstanowe przyciski ACT nie muszą należeć do wspólnej grupy odczytu stanów. Po zmianie konfiguracji WEB przeładuj integrację, aby pobrała aktualną przynależność do grup.

> **Uwaga:** Po wybraniu określonych encji niezaznaczone encje zostają usunięte z rejestru encji Home Assistant. Przy ich ponownym dodaniu indywidualne ustawienia mogą zostać utracone.

---

## Bezpieczeństwo

> ⚠️ **Ważne:** Jeśli ABB Egon jest wystawiony bezpośrednio do publicznego internetu przez HTTP, komunikacja nie jest szyfrowana. Dane logowania i ruch sieciowy mogą zostać przechwycone.

Zalecane działania:
- użyj **VPN**,
- ogranicz dostęp przez reguły **firewall**,
- zezwól tylko na wybrane adresy IP,
- nie wystawiaj urządzenia bezpośrednio do internetu bez dodatkowej ochrony.

---

## O projekcie

Ten projekt to integracja społecznościowa dla użytkowników ABB Egon, którzy chcą sterować swoimi urządzeniami i monitorować je przez Home Assistant. Korzysta wyłącznie z lokalnej komunikacji i nie wymaga usług chmurowych ani kont zewnętrznych.

---

## Ważne informacje

- To nie jest oficjalny produkt ABB.
- Projekt nie jest oficjalnie wspierany przez ABB.
- Korzystasz na własną odpowiedzialność.
- Działanie może zależeć od konkretnej wersji modułu komunikacyjnego lub od sposobu wdrożenia ABB Egon.

---

## Wsparcie projektu

Ten projekt jest darmowy i open source. Jeśli oszczędził Ci czas lub ulepszył Twój smart home, możesz wesprzeć dalszy rozwój drobną wpłatą:

☕ **Postaw kawę przez Revolut:**  
[https://revolut.me/sdaddy](https://revolut.me/sdaddy)

![Revolut QR](https://raw.githubusercontent.com/VladinoUs/abb_egon/main/revolut_qr.png)

---

## Licencja

Projekt ten rozpowszechniany jest na licencji **MIT**.

