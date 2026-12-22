# CRA Threat Matrix

Offene Wissensbasis mit **62 Angriffstechniken gegen industrielle Produkte** (SPS, Gateways, HMIs, Feldgeräte,
Engineering-Software, Backends, Luft- und Raumfahrt) – gemappt auf den **Cyber Resilience Act** (Verordnung (EU) 2024/2847, Anhang I),
**IEC 62443-4-2**, **MITRE ATT&CK® for ICS** und **MITRE EMB3D™**.

**Produkt-Check (neu in v0.2):** Produktart wählen, Annahmen anpassen – die Seite bewertet jede Technik für das eigene
Produkt (Wahrscheinlichkeit × Auswirkung, je 1–3), zeigt die betroffenen CRA-Anforderungen und erzeugt einen
druckfertigen **Bericht** (`profil.html`) sowie ein vorausgefülltes **Risikoregister** (CSV). Alles läuft im Browser;
das Profil steht nur im URL-Fragment (`#p=…`) und wird nie an einen Server gesendet. Die Regeln je Technik stehen
offen in `data/matrix.json` (Feld `rule`, Modell unter `profile`).

Zu jeder Technik: Mechanismus, Praxisfall mit Quelle, CRA-Anforderung, Gegenmaßnahmen im Design und der Test,
der den Schutz nachweist. Dazu neun reale Angriffsketten (Stuxnet, Ukraine 2015, Triton, Viasat u. a.).

**KI im Produkt (neu in v0.6):** Vier Techniken gegen KI in Maschinen und Geräten, CTM-T059 bis CTM-T062: Prompt Injection,
getäuschte Erkennung, ausgetauschte Modelle, Agenten mit zu vielen Rechten. Verweise auf MITRE ATLAS stehen im Feld `note`.
Der Produkt-Check fragt dafür zwei Merkmale ab: KI-Modell an Bord und KI-Assistent oder KI-Agent.

**Luft- und Raumfahrt (neu in v0.5):** Produktart für Bodensegment, Terminals, Drohnen und Bordkomponenten,
Optionen für Funk-Steuerstrecken und GNSS, dazu CTM-T057 (Funk-Steuerbefehle fälschen oder wiederholen) und
CTM-T058 (GNSS-Täuschung und -Störung) mit Verweis auf SPARTA. Zertifizierte Luftfahrtprodukte nach
Verordnung (EU) 2018/1139 sind vom CRA ausgenommen.

Live: https://matrix.cyken.de · Herausgeber: [CYKEN GmbH](https://cyken.de)

## Aufbau

```
data/matrix.json   einzige Datenquelle (Techniken, Taktiken, CRA, Normen, Ketten, Produkt-Check-Regeln)
build.py           Generator, nur Python-Standardbibliothek
assets/            CSS, JavaScript, Schriften (selbst gehostet), Favicon, Vorschaubild
docs/              erzeugte Seite – wird von GitHub Pages ausgeliefert
```

`build.py` erzeugt für jede Technik und jede CRA-Anforderung eine eigene statische Seite (gut für Suchmaschinen und
KI-Suche), dazu `sitemap.xml`, `robots.txt`, `llms.txt`, JSON-LD, den CSV-Export und die Datei `CNAME`.

## Ändern

1. `data/matrix.json` bearbeiten (z. B. Technik ergänzen, Praxisfall hinzufügen).
2. `python3 build.py` ausführen.
3. `docs/` mit committen und pushen.

Die Domain steht in `data/matrix.json` unter `meta.site_url`; daraus entsteht `docs/CNAME`.

## Veröffentlichen auf GitHub Pages mit eigener Domain

1. Repository anlegen, z. B. `IsiOz/cra-threat-matrix` (öffentlich), und diesen Ordner pushen.
2. **Settings → Pages → Build and deployment:** Source „Deploy from a branch“, Branch `main`, Ordner `/docs`.
3. **DNS bei Strato:** Subdomain `matrix` für `cyken.de` anlegen und einen **CNAME** auf `isioz.github.io` setzen.
4. In **Settings → Pages** die Custom Domain `matrix.cyken.de` prüfen lassen und **Enforce HTTPS** aktivieren.
5. Empfohlen: die Domain unter den Pages-Einstellungen des GitHub-Kontos verifizieren (Schutz vor Domain-Übernahme).

Hinweis Datenschutz: GitHub Pages verarbeitet als Hoster IP-Adressen der Besucher. Die Seite selbst setzt keine
Cookies und lädt keine externen Ressourcen. Die verlinkte Datenschutzerklärung auf cyken.de sollte GitHub als
Hoster nennen.

## Lizenz

- Code: [MIT](LICENSE)
- Daten und Texte: [CC BY 4.0](LICENSE-DATA.md)

Keine Rechtsberatung. ATT&CK® ist eine eingetragene Marke und EMB3D™ eine Marke der MITRE Corporation; dieses Projekt
ist nicht mit MITRE, ISA oder IEC verbunden.

## Mitmachen

Fehler, fehlende Techniken oder neue Praxisfälle: gern als Issue oder Pull Request – mit Quelle.

## Pflege

- `python3 build.py` baut die Live-Version mit Content-Security-Policy. `python3 build.py --preview` baut ohne CSP, nur für Vorschauen.
- `docs/.well-known/security.txt` läuft am 30.11.2027 ab. Datum in `build.py` erneuern, neu bauen, pushen.
- Konfiguration (URLs, Kontakt, Version, Stand): `data/matrix.json` → `meta`.
