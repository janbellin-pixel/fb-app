# Einrichtung der Mitglieder-App

Diese Anleitung führt in zwei Etappen zur fertigen App:

- **Teil A – Prototyp** mit deinem eigenen Google-Konto (ca. 30 Minuten)
- **Teil B – Echtbetrieb** im Google Workspace der Verbindung für alle Mitglieder

Danach folgen **Teil C – Daten pflegen** (so kommen Termine, News, Zeitungen und Fotos in die App) und **Teil D – Datenschutz und Einwilligungen**.

Programmierkenntnisse brauchst du nicht. Die App legt Kalender, Tabellen und Ordner selbst an. Nur ein paar Klicks bei Google und GitHub kann dir aus Sicherheitsgründen niemand abnehmen.

> **Grundsatz der App:** Mitglieder können mit der App nur **ihre eigenen** Daten ändern: die eigene Zu-/Absage, das eigene Profil, eigene Forumsbeiträge, eigene Chat-Nachrichten und neue Chat-Unterhaltungen mit Personen. Alles Gemeinsame wird in der App nur angezeigt und direkt bei Google gepflegt (Teil C). Wie das abgesichert ist, steht unten unter [Schreibschutz](#schreibschutz).

---

## Teil A – Prototyp mit eigenem Google-Konto

### A1. Die App auf deinem Rechner starten (optional, zum Ausprobieren)

Voraussetzung: Python 3 ist installiert (unter Windows: `python --version` in der Eingabeaufforderung).

```bash
python tools/serve.py
```

Dann im Browser **http://localhost:8080** öffnen. Ohne weitere Einrichtung kannst du sofort **„Demo mit Beispieldaten ansehen“** wählen. Alle Funktionen laufen dann mit erfundenen Daten.

> Für die Installation auf dem Handy braucht die App eine `https://`-Adresse. Dafür ist Schritt A3 (GitHub Pages) da.

### A2. Google-Zugang anlegen (OAuth-Client-ID)

Die App zeigt dir alle nötigen Werte unter **Einrichtung** (auf der Anmeldeseite unten bzw. `…/#/einrichtung`) mit Kopier-Knöpfen an. Kurzfassung:

1. **Google Cloud Console** öffnen: <https://console.cloud.google.com> → oben **Projekt auswählen → Neues Projekt** (Name z. B. „Mitglieder-App“).
2. **Schnittstellen aktivieren** (jeweils öffnen → „Aktivieren“):
   - [Google Calendar API](https://console.cloud.google.com/apis/library/calendar-json.googleapis.com)
   - [Google Sheets API](https://console.cloud.google.com/apis/library/sheets.googleapis.com) (die App liest damit nur)
   - [Google Drive API](https://console.cloud.google.com/apis/library/drive.googleapis.com)
   - [People API](https://console.cloud.google.com/apis/library/people.googleapis.com)
   - [Google Chat API](https://console.cloud.google.com/apis/library/chat.googleapis.com) – nur für Teil B (Workspace)
3. **Zustimmungsbildschirm** ([Google Auth Platform → Branding](https://console.cloud.google.com/auth/branding)):
   - App-Name: `Frankonia-Brunonia`, Support-E-Mail: deine Adresse
   - **Zielgruppe: „Extern“** (für den Test mit privatem Konto)
   - Unter **Zielgruppe → Testnutzer** dich selbst und ggf. ein zweites Test-Konto eintragen (bis zu 100 möglich)
4. **Client erstellen** ([Clients → Client erstellen](https://console.cloud.google.com/auth/clients/create)):
   - Anwendungstyp: **Webanwendung**
   - **Autorisierte JavaScript-Quellen:** `http://localhost:8080` und später `https://DEINNAME.github.io`
   - **Autorisierte Weiterleitungs-URIs:** `http://localhost:8080/` und später `https://DEINNAME.github.io/fb-app/` (mit `/` am Ende, Repository-Name anpassen)
5. Die angezeigte **Client-ID** (endet auf `.apps.googleusercontent.com`) kopieren.

> **Hinweis „Google hat diese App nicht überprüft“:** Bei Test-Projekten ist das normal. Auf „Erweitert“ → „Weiter zu Frankonia-Brunonia (unsicher)“ klicken. Im Echtbetrieb mit Workspace und Zielgruppe „Intern“ entfällt der Hinweis.

### A3. Veröffentlichen mit GitHub Pages (kostenlos)

1. Auf <https://github.com> ein Konto anlegen bzw. anmelden.
2. **Neues Repository** anlegen: Name z. B. `fb-app`, Sichtbarkeit **Public**. Ein **privates** Repository geht auch, GitHub Pages braucht dafür aber einen kostenpflichtigen Tarif (GitHub Pro, Team oder Enterprise); die veröffentlichte App ist in beiden Fällen öffentlich aufrufbar. Im Code stehen keine Geheimnisse, alle Daten liegen geschützt bei Google. Das GitHub-Konto mit Zwei-Faktor-Anmeldung schützen: Wer das Repository ändern kann, bestimmt den ausgelieferten Code.
3. Alle Dateien dieses Projektordners hochladen:
   - am einfachsten mit **GitHub Desktop** (Ordner hinzufügen → „Publish repository“), oder
   - im Browser: „Add file → Upload files“ und den Ordnerinhalt hineinziehen.
4. Im Repository: **Settings → Pages → Build and deployment → Source: „GitHub Actions“**.
   Der mitgelieferte Ablauf (`.github/workflows/pages.yml`) veröffentlicht die App ab jetzt bei jedem Hochladen automatisch.
5. Nach 1–2 Minuten ist die App unter `https://DEINNAME.github.io/fb-app/` erreichbar.
6. Diese Adresse in der Google Cloud Console beim Client unter **JavaScript-Quellen** (`https://DEINNAME.github.io`) und **Weiterleitungs-URIs** (`https://DEINNAME.github.io/fb-app/`) ergänzen.

**Wer kann am Repository etwas ändern?** Ein öffentliches Repository kann jeder **ansehen**, aber nur der Inhaber und ausdrücklich eingeladene Mitarbeiter können etwas **hochladen**. Fremde können höchstens Änderungen vorschlagen („Pull Request“); das ändert nichts, solange sie niemand annimmt. Veröffentlicht wird nur bei Uploads in den Hauptzweig `main` (siehe `.github/workflows/pages.yml`), also nie durch fremde Vorschläge. Mitgliederdaten stehen nicht im Repository, die liegen bei Google.

So bleibt es dabei:
- **Zwei-Faktor-Anmeldung** für das GitHub-Konto einschalten (Settings → Password and authentication). Das ist der wichtigste Schutz, denn der Code bestimmt, was die App mit den Rechten der Mitglieder tut.
- **Mitarbeiter** (Settings → Collaborators) nur bewusst eintragen, z. B. einen Vertreter.
- **Vorschläge von Unbekannten** nicht annehmen.
- Optional eine Regel für `main` anlegen (Settings → Rules → Rulesets): „Restrict deletions“ und „Block force pushes“.
- Ist die GitHub-Anmeldung auf einem PC gespeichert (z. B. damit Claude hochladen kann), das Windows-Konto beim Verlassen sperren.

**Notfall:** Wird das GitHub-Konto doch einmal übernommen, sperrt ein Admin die App sofort für alle (Admin-Konsole → Sicherheit → Zugriffs- und Datenkontrolle → API-Steuerung → App-Zugriff verwalten). Danach den Code prüfen und zurücksetzen. Ohne Sperre könnte ein manipulierter Code lesen, was das jeweilige Mitglied lesen darf. Neue Berechtigungen müsste Google jedem Mitglied aber erst zur Zustimmung vorlegen.

### A4. In der App einrichten

1. App öffnen → unten **„Einrichtung (Admins)“** bzw. `…/#/einrichtung`.
2. **Google-Zugang:** Client-ID einfügen → Speichern.
3. **Mit Google anmelden.**
4. **Optionen:** Für den Prototyp kannst du unter **„Test-Mitglieder“** ein zweites Google-Konto eintragen. Es bekommt dann Lesezugriff und Einladungen. Workspace-Domain und Gruppe bleiben leer. Unter **Datenschutz** Verein, Anschrift und Kontakt-E-Mail eintragen (siehe Teil D).
5. **Kalender, Tabellen und Ordner → „2. Fehlendes neu anlegen“.** Ist noch nichts verbunden, legt die App alles neu an – in deinem Google Drive den Ordner *„Frankonia-Brunonia – Mitglieder-App“* mit
   - Tabelle **Adressverzeichnis**,
   - Tabelle **News**,
   - Ordner **Bundesbote** (auf Wunsch mit drei Beispielausgaben),
   - Ordner **Liedermappe** (leer – Noten als PDF oder Bild hineinlegen),
   - Ordner **DS-Zeitung** (leer – Ausgaben als PDF hineinlegen),
   - Ordner **Galerie** (auf Wunsch mit drei Beispielalben),
   - und einen neuen Google-Kalender **„Frankonia-Brunonia“** mit Beispielterminen.

   Außerdem entsteht – bewusst **außerhalb** dieses Ordners – die vertrauliche Tabelle **„Einwilligungen (vertraulich)“** (Teil D).

   Alles wird für die Mitglieder **nur lesbar** freigegeben, die Einwilligungsliste gar nicht. Für den neuen Kalender fragt Google einmal nach der Berechtigung „Kalender verwalten“; sie wird nur für diesen Schritt gebraucht. Die Beispieldaten sind nur beim Start von Grund auf vorausgewählt. Vorhandene Daten fasst der Knopf nie an (siehe B3).
6. **„Verbindung prüfen (nur lesend)“** – alles sollte grün sein (gelb = Hinweis, rot = Fehler).
7. **„Einstellungen in Google Drive speichern“**: legt `config_private.json` in deinem Drive an – lesbar für die Domain bzw. die Test-Mitglieder, nicht öffentlich (E43). Danach **config.js herunterladen** (es enthält nur noch Client-ID, Domain, die ID dieser Datei, den Demo-Schalter und die Datenschutz-Angaben) und im GitHub-Repository die Datei `config.js` damit ersetzen (Datei öffnen → Stift-Symbol bzw. „Upload files“). Erst dann gelten die Einstellungen für alle, die die App öffnen, vorher nur in deinem Browser. Spätere Änderungen genügt es in Drive zu speichern.

### A5. Testen

- Mit dem zweiten Test-Konto die App öffnen (z. B. im privaten Fenster oder auf dem Handy) und anmelden. Beim ersten Öffnen erscheint die Datenschutz-Abfrage.
- Einen Termin öffnen und **Zusagen**. Im Google Kalender des Test-Kontos erscheint der Termin als „Zugesagt“.
- Im Google Kalender selbst zu- oder absagen; die App zeigt die Antwort an.
- Profil ausfüllen, im Forum schreiben, im Bundesboten und in der DS-Zeitung blättern, ein Lied in der Liedermappe öffnen, Galerie ansehen.
- Unter **Mehr → Schriftgröße** die Stufen „Groß“ und „Sehr groß“ ausprobieren.

---

## Teil B – Echtbetrieb im Google Workspace der Verbindung

Die App bleibt dieselbe, nur die Google-Seite wird „richtig“ eingerichtet. Am besten macht das ein Workspace-Admin.

### B1. Google-Cloud-Projekt im Workspace

1. Mit einem Admin-Konto der Verbindung ein neues Projekt in der Google Cloud Console anlegen (wie A2) und alle **fünf** Schnittstellen aktivieren, inklusive **Google Chat API**.
2. Zustimmungsbildschirm mit **Zielgruppe „Intern“**. Dann können sich nur Konten der Verbindung anmelden, es gibt keine Testnutzer-Grenze und keine „nicht überprüft“-Warnung.
3. Client wie in A2 anlegen (JavaScript-Quelle und Weiterleitungs-URI der veröffentlichten App).
4. **Google Chat API → Konfiguration** öffnen und ausfüllen: App-Name „Frankonia-Brunonia“, Avatar-URL z. B. `https://DEINNAME.github.io/fb-app/assets/icons/icon-192.png`, Beschreibung. „Interaktive Funktionen“ können aus bleiben. Ohne diese Konfiguration verweigert Google den Chat-Zugriff. Außerdem müssen in der Admin-Konsole **Chat-Apps erlaubt** sein (B2): Nachrichten aus der App zeigt Google als „über Frankonia-Brunonia“ an – sind Chat-Apps gesperrt, kann das Senden scheitern, während Lesen geht.

### B2. Einstellungen in der Admin-Konsole (admin.google.com)

| Einstellung | Wo | Wozu |
|---|---|---|
| **Gruppe „mitglieder@…“** mit allen Mitgliedern anlegen (optional) | Verzeichnis → Gruppen | Nicht nötig: Anmelden kann jedes Konto der Domain, und zu- oder absagen kann jeder auch ohne Einladung (über die App). Lädt man die Gruppe zu Terminen ein, stehen sie zusätzlich in den Kalendern der Mitglieder und die Antworten im Google Kalender. Lesefreigaben gehen ohne Gruppe auch an die ganze Domain |
| Gruppe: „Wer kann Beiträge posten“ → mindestens **Organisation** | Gruppeneinstellungen | Kalendereinladungen an die Gruppe kommen an |
| **Kontaktfreigabe / Verzeichnis sichtbar** | Verzeichnis → Verzeichniseinstellungen → Freigabeeinstellungen | Mitgliederliste mit Fotos in der App |
| Nutzer dürfen **Profilfoto ändern** | Konto → Kontoeinstellungen → Profil | Jeder pflegt sein Foto selbst |
| Freigabe von Drive-Dateien **innerhalb der Organisation** erlaubt | Apps → Google Workspace → Drive und Docs → Freigabeeinstellungen | Profile und Forumsbeiträge (kleine Dateien im eigenen Drive) sind für alle Mitglieder lesbar |
| **App als vertrauenswürdig** markieren (falls Drittanbieter-Apps eingeschränkt sind) | Sicherheit → API-Steuerung → App-Zugriff verwalten | Mitglieder können sich ohne Rückfrage anmelden |
| Freigabe **außerhalb der Organisation** einschränken (empfohlen, falls ihr nichts nach außen teilt) | Apps → Google Workspace → Drive und Docs → Freigabeeinstellungen | „Jeder mit dem Link“ ist dann nicht mehr möglich. Wichtig, weil die IDs in der öffentlichen `config.js` stehen |
| Google Chat aktiviert, Räume angelegt (z. B. „Allgemein“, „Aktivitas“, „Altherrenschaft“) | Apps → Google Workspace → Google Chat | Chat in der App |
| **Chat-Apps erlauben:** „Nutzern erlauben, Chat-Apps zu installieren“ (engl. „Allow users to install Chat apps“) auf **An** – für die oberste Organisationseinheit, nicht nur für eine Unter-Einheit | Apps → Google Workspace → Google Chat → Chat-Apps | Senden aus der App. Sonst kann Google das Senden ablehnen, Lesen geht trotzdem |
| **Chateinladungen automatisch annehmen:** „Ein“ (gilt für Personen in der eigenen Organisation) | Apps → Google Workspace → Google Chat → Chateinladungen | Sonst ist die erste Direktnachricht von jemandem bei Google eine **Nachrichtenanfrage**: Der Empfänger kann sie lesen (auch in der App), antworten aber erst, wenn er sie in Google Chat unter „Neuer Chat › Nachrichtenanfragen“ annimmt |
| **Postfach `adressaenderung@…`** (Gruppe oder Alias, z. B. für den Schriftwart) | Verzeichnis → Gruppen bzw. Nutzer → Alternative E-Mail-Adressen | Empfänger der vorbereiteten Adressänderungen aus „Mein Profil“ (ohne Umlaut, siehe `adressaenderung` in config.js) |

### B3. Daten einrichten

In der App unter **Einrichtung** (als Admin angemeldet):

1. **Optionen:** Workspace-Domain (z. B. `frankonia-brunonia.de`), Mitglieder-Gruppe (`mitglieder@…`, falls vorhanden), **Admins** (nur sie sehen die Einrichtung und die Liste „Papierpost abbestellen“), **Aktiven- und Altherrenvorstand** (E-Mail-Adressen für die Knöpfe „… kontaktieren“ im Chat, E45), die **E-Mail für Zugangsdaten** (steht in der vorbereiteten Einladung in die App, E58) und die Angaben zum **Datenschutz** eintragen → „Optionen speichern“.
2. **„1. Vorhandenes verbinden“:** die Links zu dem eintragen, was es schon gibt – Kalender, Mitgliederliste, Ordner mit dem Bundesboten, mit der DS-Zeitung, mit der Liedermappe, mit den Fotos und (freiwillig) der **Ordner für Foto-Uploads** (E46) → „Übernehmen“. Den Upload-Ordner in Drive für die Mitglieder als **Mitbearbeiter** freigeben und nicht in den Galerie-Ordner legen. Es genügen die Links aus der Adresszeile bzw. „Link kopieren“; beim Kalender auch der Link aus den Kalendereinstellungen („Kalender-ID“, „Öffentliche Adresse“ oder der Link zum Hinzufügen des Kalenders). Hat die Mitgliederliste mehrere Tabellenblätter, das richtige unter „Tabellenblatt“ angeben – andere Blätter liest die App nicht.
3. **„Verbindung prüfen (nur lesend)“** und die Hinweise abarbeiten (siehe unten). Die Prüfung ändert nichts.
4. **„2. Fehlendes neu anlegen“:** legt nur noch an, was nicht verbunden ist – typischerweise die **News-Tabelle** und die **Einwilligungsliste**. Was verbunden ist, wird dabei weder verändert noch neu freigegeben; Beispieldaten sind hier nicht vorausgewählt.
5. **Gruppen (E41/E52, freiwillig):** Stehen in der privaten Konfiguration (`config_private.json`, E43) unter `gruppen.adressen` Google-Gruppen (z. B. `bundesbrueder@`, `chordamen@`, `verkehrsgaeste@`, `gaeste@`), legt **„Fehlende Gruppen-Kennungen anlegen“** je Gruppe eine kleine Datei in deiner „Meine Ablage“ an, die nur diese Gruppe lesen kann (ohne Benachrichtigung). Daran erkennt die App, wer zu welcher Gruppe gehört. Welche Bereiche eine Gruppe **nicht** sieht, hakst du unter **Optionen → Gruppen** an („Optionen speichern“, dann „Einstellungen in Google Drive speichern“; in der Datei steht es unter `gruppen.ohne`, Links: `links[].ohne`). Vorher die Gruppen in der Admin-Konsole anlegen und füllen. Die Kennungen bitte nicht löschen oder weiter freigeben – die Prüfung meldet beides.
   - Ausblenden betrifft nur die App. **Die Daten selbst schützen die Drive-Freigaben:** das Adressverzeichnis nur für `bundesbrueder@` freigeben, den Galerie-Ordner und den Upload-Ordner nur für `bundesbrueder@` und `verkehrsgaeste@` (nicht für `chordamen@`, nicht für die Domain). Forumsbeiträge bleiben für die Domain lesbar. Nach dem Anhaken einmal **„Verbindung prüfen“**: Sie nennt Freigaben, die eine ausgeblendete Gruppe noch hat.
   - Einstellung der Verbindung (Stand 29.10.2026, E52): Chordamen und Verkehrsgäste ohne Adressverzeichnis, Chordamen zusätzlich ohne Galerie, Gäste ohne Adressverzeichnis, Forum, Wiki und Galerie. So steht es auch in der Vorlage `config_private.beispiel.json`.
   - Wer noch in keiner Gruppe ist, sieht alles. Admins sehen immer alles.
6. Noch einmal prüfen, dann **„Einstellungen in Google Drive speichern“** und – nur beim ersten Mal – das neue **config.js** veröffentlichen (A4, Schritt 7).

Bis zum Speichern in Google Drive gelten die Einträge nur in deinem Browser – so kannst du alles in Ruhe prüfen. Öffentlich werden die IDs dabei nicht: Sie stehen nur in der privaten Datei, die nur Konten der Domain lesen können (E43).

**Was die Prüfung meldet** (gelb = bitte ansehen, rot = Fehler):

| Meldung | Bedeutung | Abhilfe |
|---|---|---|
| „Jeder mit dem Link“ hat Zugriff | Wer die ID kennt, könnte im Internet mitlesen (bis E43 stand sie im öffentlichen `config.js`, in dessen Versionsgeschichte steht sie weiter) | In Google Drive „Teilen → Allgemeiner Zugriff“ auf „Eingeschränkt“ oder die Domain stellen |
| Bearbeiten dürfen Gruppe/Domain | Mitglieder könnten Daten ändern | Gruppe bzw. Domain auf „Betrachter“ stellen; Bearbeiten nur für einzelne Verantwortliche |
| Keine Lesefreigabe für Gruppe/Domain | Die Mitglieder sehen die Daten in der App nicht. Mit Gruppen (E41) zählen Freigaben für die Gruppen, die den Bereich sehen | Gruppe(n) bzw. Domain als „Betrachter“ hinzufügen |
| „… sieht „Bereich“ in der App, hat hier aber keine Freigabe“ | Diese Gruppe sieht den Bereich, kann die Daten aber nicht lesen | Gruppe als „Betrachter“ hinzufügen (oder ihre Mitglieder einzeln) |
| „… kann die Daten lesen, sieht „Bereich“ in der App aber nicht“ bzw. „Für alle in … freigegeben – damit können auch …“ | Die App blendet den Bereich für diese Gruppe nur aus – über Google Drive könnte sie die Daten trotzdem lesen | Freigabe für diese Gruppe entfernen bzw. statt der Domain nur die übrigen Gruppen freigeben |
| „Kennung „…“ ist nicht für …@ freigegeben“ | Beim Anlegen gab es die Gruppe noch nicht (die Freigabe scheiterte) | Gruppe in der Admin-Konsole anlegen, dann „Fehlende Gruppen-Kennungen anlegen“ – das holt die Freigabe nach |
| Gehört einem Konto außerhalb der Domain | Die Datei liegt z. B. in einem privaten Google-Konto | Eigentum an ein Konto der Verbindung übertragen (oder in eine geteilte Ablage verschieben) |
| Spalten sehen vertraulich aus | z. B. IBAN, Beitrag, Bemerkung – wer die Tabelle lesen darf, sieht sie | Eigene Tabelle nur mit den freigebbaren Spalten anlegen (siehe unten) und diese verbinden |
| Termine ohne Einladung an die Mitglieder-Gruppe (Hinweis) | Zu- und Absagen laufen dort über die App, im Google Kalender sind sie nicht sichtbar | Nur falls gewünscht: Gruppe als Gast hinzufügen, automatisch mit B4 |
| Freigaben nicht einsehbar | Nur Inhaber und Bearbeiter sehen Freigaben | Als Inhaber/Bearbeiter prüfen oder in Google Drive selbst nachsehen |
| Google-Verzeichnis: nur ein Konto bzw. „People API … disabled“ | „Mitglieder“ zeigt dann nur das eigene Konto | Admin-Konsole → Verzeichnis → Verzeichniseinstellungen → Freigabeeinstellungen → **Kontaktfreigabe** einschalten bzw. in der Cloud Console die People API aktivieren. Neue Konten erscheinen teils erst nach einigen Stunden |
| Google Chat: „Google Chat app not found“ | Die Chat-Schnittstelle ist im Cloud-Projekt nicht konfiguriert | Cloud Console → Google Chat API → Konfiguration: App-Name, Avatar, Beschreibung (B1, Schritt 4) |
| Google Chat: Lesen geht, Antworten nicht („Antworten noch nicht möglich“ – im Chat sowie bei „Nachricht“ und „Bierjunge“ im Profil) | Meist eine noch nicht angenommene **Nachrichtenanfrage**: Schreibt jemand zum ersten Mal, muss der Empfänger sie annehmen – bis dahin kann er nur lesen; Google Chat meldet beim Öffnen „kein Mitglied“. Seltener: Chat-Apps in der Admin-Konsole gesperrt (Grund steht dann in der Meldung) | Empfänger: Google Chat → Neuer Chat → Nachrichtenanfragen → Annehmen. Dauerhaft: Chateinladungen automatisch annehmen (B2). Bei gesperrten Chat-Apps: Chat-Apps erlauben (B2) |
| Google Chat: „Google Chat für dein Konto nicht verfügbar“ (nur bei einzelnen Konten) | Google verweigert dem Konto schon das Lesen: Google Chat ist für seine Organisationseinheit bzw. Gruppe aus, dem Konto fehlt die Lizenz, oder das Konto ist ganz neu (Dienste brauchen manchmal einige Stunden). Den Grund von Google zeigt die Meldung | Admin-Konsole → Verzeichnis → Nutzer → Name → Apps bzw. Lizenzen: Google Chat muss „An“ sein; sonst Apps → Google Workspace → Google Chat → Dienststatus für die Organisationseinheit einschalten. Gegenprobe: Kann das Mitglied chat.google.com direkt öffnen? |
| Galerie, Liedermappe oder Bundesbote: „Kein Zugriff“ bei einzelnen Mitgliedern | Das Konto darf den Ordner nicht lesen – z. B. noch nicht in der Gruppe (`chordamen@` …), die Gruppe nicht freigegeben oder die Aufnahme in die Gruppe noch nicht bei Google angekommen (kann etwas dauern) | In der Admin-Konsole die Gruppenmitgliedschaft prüfen; „Verbindung prüfen“ nennt Gruppen ohne Freigabe. Gegenprobe: Sieht das Mitglied den Ordner direkt in Google Drive? (Seit 24.10.2026 reicht eine Freigabe nur für den Ordner – die Mitgliedschaft in der geteilten Ablage braucht es nicht.) |
| Liedermappe: weitere Dateien bzw. ohne Liednummer (Hinweis) | Word-, MuseScore- oder HEIC-Dateien zeigt die App nicht an; Lieder ohne Nummer stehen nach Titel am Ende | Als PDF oder JPG ablegen; Dateiname mit Nummer, z. B. „012 Titel.pdf“ |
| Google Chat: keine Räume | Jeder sieht nur Unterhaltungen, in denen er Mitglied ist | In der App „Neue Nachricht“ bzw. „Neue Gruppe“ – oder in einer Gruppe unter „Personen“ neue Konten hinzufügen |

Die Rechte sehen danach so aus:

| Datei | Mitglieder | Wer pflegt sie (direkt bei Google) |
|---|---|---|
| Kalender | nur Lesen + eigene Antwort | Inhaber; Chargen per Kalender-Freigabe „Änderungen an Terminen vornehmen“ |
| Tabelle Adressverzeichnis | nur Lesen | Admins / Schriftwart in Google Tabellen |
| Tabelle News | nur Lesen | Redaktion in Google Tabellen (in Drive als „Bearbeiter“ hinzufügen) |
| Ordner Bundesbote | nur Lesen | Redaktion lädt PDFs in Google Drive hoch |
| Ordner Liedermappe | nur Lesen | Liederwart legt Noten in Google Drive ab |
| Ordner DS-Zeitung | nur Lesen | Verantwortliche legen die PDFs in Google Drive ab |
| Ordner Galerie | nur Lesen | Admins / Fotowart legen Alben in Google Drive an |
| Ordner für Foto-Uploads (freiwillig, E46) | **Mitbearbeiter** – hier laden Mitglieder Fotos hoch | ein Vorstandsmitglied sortiert sie regelmäßig in die Galerie ein |
| Profil und Forumsbeiträge | Lesen | jedes Mitglied seine eigenen: kleine Dateien im eigenen Drive, die die App anlegt |
| Einwilligung (je Mitglied) | **kein Zugriff** – nur das Mitglied selbst und die Datenschutz-Verantwortlichen | jedes Mitglied seine eigene, in der App |
| Einwilligungsliste (vertraulich) | **kein Zugriff** – nur die Datenschutz-Verantwortlichen (lesen) | nur das Konto, dem sie gehört – automatisch durch App bzw. Skript |
| Papierpost-Wahl (je Mitglied, E44) | **kein Zugriff** – nur das Mitglied selbst und die Admins | jedes Mitglied seine eigene, in der App |

Eine **bestehende Adressliste** kann weiterverwendet werden. Die App erkennt übliche Spaltennamen (Vorname, Nachname oder „Name“ – auch als „Nachname, Vorname“; steht daneben „Vorname“, ist „Name“ der Nachname –, Straße und Hausnummer, PLZ und Ort – auch zusammen in einer Spalte –, Telefon, Mobil, E-Mail, Geburtstag, Status, Kneipname bzw. „v/o“ …) selbst, auch wenn über den Spaltennamen noch eine Titelzeile steht. Unbekannte Spalten zeigt sie zusätzlich an. Gelesen wird nur ein Tabellenblatt: das unter „Tabellenblatt“ eingetragene, sonst „Adressen“, sonst das erste. Die Prüfung zeigt, welche Spalten erkannt wurden. Steht in der Spalte *E-Mail* eine private Adresse, ordnet die App den Eintrag über den Namen dem Google-Konto zu (nur bei eindeutigem Namen).

> **Vertrauliche Spalten:** Wer eine Tabelle lesen darf, sieht alle ihre Spalten – in der App und direkt in Google Tabellen. Enthält die Mitgliederliste auch Interna (Bankverbindung, Beiträge, Bemerkungen …), dafür eine eigene Tabelle anlegen, die nur die freigebbaren Spalten übernimmt, z. B. mit `=IMPORTRANGE("<Link der Mitgliederliste>"; "Aktive!A:H")`, und **diese** verbinden und freigeben. Die Originalliste bleibt dann nur für den Schriftwart sichtbar.

> Wichtig bei vorhandenen Dateien: Gib der Mitglieder-Gruppe bzw. der Domain dort **nur Leserechte** („Betrachter“) und nie „Jeder mit dem Link“. Die App schreibt nie hinein, Bearbeitungsrechte braucht also kein Mitglied.

Danach **„Einstellungen in Google Drive speichern“** (und beim ersten Mal das neue `config.js` veröffentlichen, A4 Schritt 7).

### B4. Termine automatisch verknüpfen (empfohlen, optional)

Die App ändert selbst keine Termine. Damit Termine aus dem Google Kalender trotzdem den Link zur App und die Einladung an alle bekommen, gibt es das Apps-Script `apps-script/Automatik.gs`. Es läuft **im Konto des Kalender-Inhabers** und trägt stündlich automatisch ein:

1. den Link zur App in die Beschreibung und
2. die Mitglieder-Gruppe als Gast (damit alle zu- oder absagen können).

Einrichtung: Die Anleitung steht oben in der Datei (5 Minuten, kein Programmieren). Ohne das Skript: Gruppe beim Anlegen des Termins selbst als Gast hinzufügen.

**Push-Mitteilungen (optional, E50/E51):** Damit die App auch bei geschlossener App meldet, wenn es neue News, Forumsbeiträge, Termine oder Ausgaben von Bundesbote und DS-Zeitung gibt, schickt das Apps-Script `apps-script/Push.gs` alle 10 Minuten verschlüsselte Mitteilungen an die Geräte, die Push eingeschaltet haben. Jede Minute meldet es außerdem „Direktnachricht“, „Gruppennachricht“ oder „Bierjunge!“, wenn jemand **aus der Mitglieder-App** schreibt – ohne Inhalt und ohne Absender; nur der Bierjunge nennt, wer ihn geschickt hat („Carl Beispiel hat dir einen angehängt!“): Die App des Absenders legt dafür in dessen Drive nur ab, wem er zuletzt geschrieben hat (eine Stunde lang), lesbar allein für das Konto des Skripts. Es liest nur und ändert nichts.

1. Im Konto, das die Mitteilungen verschicken soll (am besten ein Admin), auf https://script.google.com ein **eigenes, neues Projekt** anlegen und den Inhalt von `Push.gs` einfügen.
2. Projekteinstellungen (Zahnrad) → „Manifestdatei „appsscript.json“ im Editor anzeigen“ anhaken. Im Editor `appsscript.json` öffnen und den Inhalt von `apps-script/Push.appsscript.json` einfügen: Das gibt dem Skript nur Lese-Rechte und schaltet Kalender-, Drive- und Sheets-Dienst ein.
3. In `Push.gs` oben unter `EINSTELLUNGEN` die ID der privaten Konfiguration eintragen (`privateConfigId` aus `config.js`).
4. Oben die Funktion **„einrichten“** wählen, ▶ Ausführen, Berechtigungen bestätigen. Im Ausführungsprotokoll stehen danach **Konto** und **öffentlicher Schlüssel**.
5. In der App unter **Einrichtung → Optionen → Push-Mitteilungen** beides eintragen, „Optionen speichern“ und danach „Einstellungen in Google Drive speichern“.

Danach kann jedes Mitglied Push unter **Mehr → Einstellungen** für sein Gerät einschalten und wählen: News, Forum, Termine, Bundesbote, DS-Zeitung, „Direktnachrichten und Bierjungen“, „Gruppen und Räume“ (vorgewählt ist alles außer „Gruppen und Räume“; wer Push schon an hatte, bekommt Bundesbote und DS-Zeitung einmal dazu, E68). Beim nächsten Durchlauf bekommt das Gerät eine Bestätigung. **Neue Fassung von `Push.gs`** (z. B. die Chat-Hinweise aus E51, der Absender beim Bierjungen, 29.10.2026, oder der Bundesbote, E68, 27.11.2026): Code im Projekt ersetzen (die ID bei `konfigurationId` wieder eintragen) und **„einrichten“ erneut ausführen** – das legt fehlende Auslöser an, der Schlüssel bleibt. Auf iPhone und iPad geht Push nur mit der App auf dem Home-Bildschirm (ab iOS 16.4). Den Ablauf zeigt das Ausführungsprotokoll des Skripts („3 Neuigkeit(en), 42 Gerät(e) …“). Abschalten: Funktion „abschalten“. Neuer Schlüssel: „schluesselErneuern“, dann den neuen Schlüssel in der App eintragen – die Geräte melden sich beim nächsten Öffnen der App von selbst neu an.

### B5. Verteilen an die Mitglieder

- **Anleitung als PDF** (mit QR-Code, Installation, „Was finde ich wo?“) mit der echten Adresse erzeugen:

  ```bash
  python tools/make_anleitung.py https://DEINNAME.github.io/fb-app/
  ```

  Ergebnis: `docs/Anleitung-Mitglieder-App.pdf` und `docs/qr-code.png`. Die PDF per E-Mail oder im Chat verschicken bzw. ausdrucken.
- In der App unter **Mehr → App installieren** gibt es den QR-Code ebenfalls, zum Zeigen auf dem Handy oder Teilen.
- Erinnerung an alle: einmal anmelden, **Profil ausfüllen**, App auf den Startbildschirm legen.
- **Benachrichtigungen:** Mitteilungen bei neuen News, Forumsbeiträgen, Terminen und Ausgaben von Bundesbote und DS-Zeitung sowie bei Nachrichten, die jemand aus der Mitglieder-App schickt, schaltet jedes Mitglied selbst ein (Mehr › Einstellungen › Push-Mitteilungen; dafür muss `Push.gs` eingerichtet sein, B4). Für Nachrichten, die direkt in Google Chat geschrieben werden, gibt es bei geschlossener App die App **„Google Chat“**. Zahlen und Hinweise in der offenen App schaltet ebenfalls jedes Mitglied selbst ein; ohne Einschalten zeigt die App nichts an. Ausnahme: Neue Ausgaben von Bundesbote und DS-Zeitung markiert die App immer mit einem grünen Punkt am Menüpunkt, bis sie auf dem jeweiligen Gerät geöffnet wurden (E68).

### B6. DS-Zeitung automatisch holen (optional, E55)

Die Deutsche Sängerschaft veröffentlicht die DS-Zeitung etwa viermal im Jahr als PDF auf https://deutsche-sängerschaft.de/zeitung. Das Apps-Script `apps-script/DsZeitung.gs` schaut dort **täglich** nach und legt neue Ausgaben von selbst in den Ordner der DS-Zeitung – mit dem Dateinamen, den die App erwartet (`2026-2 DS-Zeitung.pdf`). Es legt nur Fehlendes an und ändert oder löscht nichts; was schon im Ordner liegt (auch von Hand, auch in Jahresordnern), erkennt es an Jahr und Nummer im Dateinamen.

1. Im Konto eines Admins (am besten dem, dem der Ordner gehört) auf https://script.google.com ein **eigenes, neues Projekt** anlegen und den Inhalt von `DsZeitung.gs` einfügen.
2. Projekteinstellungen (Zahnrad) → „Manifestdatei „appsscript.json“ im Editor anzeigen“ anhaken. Im Editor `appsscript.json` öffnen und den Inhalt von `apps-script/DsZeitung.appsscript.json` einfügen (Drive, Abruf der Website, Auslöser, E-Mail an sich selbst).
3. In `DsZeitung.gs` oben unter `EINSTELLUNGEN` die ID der privaten Konfiguration eintragen (`privateConfigId` aus `config.js`) – daraus liest das Skript den Ordner der DS-Zeitung. Alternativ direkt die Ordner-ID bei `ordnerId`.
4. Oben die Funktion **„einrichten“** wählen, ▶ Ausführen, Berechtigungen bestätigen. Das legt den täglichen Auslöser an (Stunde: `stunde`, Standard 6 Uhr) und holt gleich, was im Ordner fehlt. Das Ausführungsprotokoll sagt, was es gefunden und abgelegt hat („3 Ausgabe(n) auf der Website, 1 neu abgelegt: 2026-2 DS-Zeitung.pdf“).
5. Push dazu (E57): Mit dem aktuellen `Push.gs` meldet das Push-Skript jede neue Ausgabe im Ordner als eigenes Thema **„DS-Zeitung“** (Mehr › Einstellungen, seit E68 vorgewählt; ebenso der Bundesbote) – ohne weitere Einrichtung; bei älteren Installationen `Push.gs` neu einspielen.

Bei jeder neuen Ausgabe bekommt das Konto des Skripts eine kurze E-Mail (`mail: false` schaltet sie ab). Prüfen jederzeit mit „pruefen“; abschalten mit „abschalten“ (die Dateien bleiben). Es ist das einzige Skript mit Schreibrecht in Drive (`drive`-Scope – es muss in einen fremd angelegten Ordner schreiben); die Mitglieder-App selbst bleibt nur lesend. Wird die Website umgebaut, steht im Protokoll nur „keine Ausgaben gefunden“, und der Ordner bleibt unverändert.

### B7. DS-Zeitung in großer Schrift (optional, E70)

Die App bietet die DS-Zeitung in der Leseansicht auch in **größerer** und in **ganz großer Schrift** an (Knopf „Aa“). Diese Fassungen erzeugt ein Verantwortlicher am eigenen Rechner aus den Originalen; die App zeigt sie nur an.

1. Einmalig: Python-Pakete `pypdfium2`, `pypdf`, `reportlab` und `pillow` installieren; die Schriften Gill Sans MT und Bodoni MT kommen mit Microsoft Office. In `tools/ds_grossdruck.lokal.json` den Ordner der DS-Zeitung eintragen, wie ihn Google Drive für den Desktop zeigt: `{ "ordner": "H:/Geteilte Ablagen/…/DS-Zeitung" }`.
2. Nach jeder neuen Ausgabe: `python tools/ds_grossdruck.py alle --boegen <Ordner für die Durchsicht>`. Das Werkzeug setzt nur, was fehlt, und legt die Fassungen in den Unterordner **„Große Schrift“** (darin „Größere Schrift“ und „Ganz große Schrift“, je Jahr ein Ordner, Dateiname wie das Original).
3. Das Werkzeug meldet je Fassung „Wortprüfung: nichts fehlt, nichts doppelt“. Die Übersichtsbögen kurz durchsehen (Reihenfolge der Artikel, Bilder). Meldet es „ACHTUNG“, die Fassung nicht liegen lassen (Datei löschen) und das Werkzeug anpassen.

Den Ordner „Große Schrift“ nicht umbenennen und die Dateien nicht direkt in den Ordner der DS-Zeitung legen – sonst erscheinen sie als eigene Ausgaben in der Übersicht. Mit dem aktuellen `Push.gs` lösen sie keine Mitteilung aus; auch ältere Fassungen des Skripts sehen sie nicht, solange die Dateien wie oben in den Jahresordnern liegen.


### B8. Online-Reader der Deutschen Sängerschaft (optional, E71)

Die Deutsche Sängerschaft zeigt die DS-Zeitung auch in einem eigenen Reader im Internet; je Ausgabe gibt es einen Link und ein Passwort (sie kommen über den Altherrenverband). Die App zeigt beides auf der Seite **DS-Zeitung** in der Karte „Online-Reader der Deutschen Sängerschaft“: Der Knopf **„Im DS-Reader öffnen“** öffnet den Reader außerhalb der App und schickt das Passwort gleich mit; es steht außerdem daneben und liegt nach dem Tipp in der Zwischenablage.

In der privaten Konfiguration (`config_private.json`) eintragen:

```json
"dsReader": {
  "ausgaben": [
    { "ausgabe": "2027-1", "url": "https://…", "passwort": "…" }
  ],
  "anleitungId": "Drive-ID der Anleitung (PDF) oder \"\""
}
```

- `ausgabe` wie im Dateinamen (`Jahr-Nummer`), `url` nur mit `https://`, `passwort` kann fehlen (dann ein gewöhnlicher Link). Die neueste Ausgabe steht oben. Für eine neue Ausgabe einen Eintrag ergänzen.
- `anleitungId`: eine PDF, die Mitglieder lesen dürfen – z. B. die Seiten der DS-Zeitung, die den Reader erklären. Sie öffnet in der Leseansicht der App. Die Datei **nicht** in den Ordner der DS-Zeitung legen (dort gälte sie als Ausgabe).
- Links und Passwörter gehören nur in die private Konfiguration, nie ins Repository. Ohne `dsReader` bleibt die Karte ausgeblendet.

### B9. Vorstände als Admins (optional, E72)

Die Mitglieder bestimmter Google-Gruppen – z. B. `aktivenvorstand@…` und `altherrenvorstand@…` – können in der App dasselbe wie die eingetragenen Admins: News schreiben, Abbestellungen der Papierpost und Einwilligungen sehen, die Einrichtungsseite mit „Verbindung prüfen“ öffnen, die Hinweise für Admins lesen. Wechselt der Vorstand, änderst du nur die Google-Gruppe.

**Einmalig einrichten** (im Konto, dem `config_private.json` gehört):

1. In der App: Einrichtung › Optionen › **Gruppen mit Admin-Rechten** – die Adressen der Gruppen eintragen, „Optionen speichern“, dann „Einstellungen in Google Drive speichern“.
2. https://script.google.com → „Neues Projekt“ → den Inhalt von `apps-script/Vorstand.gs` einfügen.
3. Zahnrad (Projekteinstellungen) → „Manifestdatei „appsscript.json“ im Editor anzeigen“ anhaken; im Editor `appsscript.json` öffnen und durch den Inhalt von `apps-script/Vorstand.appsscript.json` ersetzen.
4. Oben im Skript bei `konfigurationId` die ID der privaten Konfiguration eintragen (`privateConfigId` aus `config.js`).
5. Funktion **einrichten** auswählen, ▶ Ausführen, Berechtigungen bestätigen (Drive, Google Groups lesen). Das Protokoll nennt je Gruppe die Zahl der Konten. Ab dann gleicht das Skript stündlich ab.
6. In der App „Verbindung prüfen“: Der Punkt „Gruppen mit Admin-Rechten“ zeigt die Konten je Gruppe und den letzten Abgleich.

**Gut zu wissen**

- Das Konto des Skripts muss die Mitgliederlisten der Gruppen sehen dürfen (Inhaber oder Manager der Gruppe, oder die Gruppe zeigt ihre Mitglieder der Organisation).
- Das Skript ändert nur `config_private.json` und darin nur den Eintrag `adminGruppen`. Es übernimmt nur Konten der eigenen Domain und höchstens 30 je Gruppe. Lässt sich eine Gruppe einmal nicht lesen, bleibt ihr letzter Stand.
- **Wer ausscheidet,** ist nach spätestens einer Stunde kein Admin mehr. Seine News aus der Amtszeit bleiben in der App stehen. Die Freigaben der Abbestellungen und Einwilligungen passen die Geräte der Mitglieder beim nächsten Öffnen der App an.
- **Einwilligungen enger fassen:** Sollen nicht alle Vorstandsmitglieder die Einwilligungen sehen, unter „Wer darf die Einwilligungen sehen?“ einzelne Adressen eintragen – dann gelten nur diese.
- **Was nur der Inhaber kann:** „Einstellungen in Google Drive speichern“ – die private Konfiguration gehört einem Konto unter `admins`, und nur dieses kann sie ändern.
- **Rechte in Google Drive** brauchen die Vorstände für all das nicht: Die App liest die gemeinsamen Daten nur, und News sind eigene Dateien im eigenen Drive. Wer Inhalte **pflegen** soll, braucht dort Rechte wie bisher, unabhängig von der App: im Google Kalender der Verbindung „Änderungen an Terminen vornehmen“, in den Ordnern von Bundesbote, Liedermappe und Galerie „Mitbearbeiter“ (in einer geteilten Ablage „Mitwirkender“), in der News-Tabelle „Bearbeiter“. Das Adressverzeichnis bleibt beim Schriftwart, `config_private.json` und die Einwilligungsliste bleiben beim Inhaber.
- Abschalten: im Skript die Funktion **abschalten** ausführen und die Gruppen in der Einrichtung streichen.

---

## Teil C – Daten pflegen

Alles Gemeinsame wird direkt bei Google gepflegt. Die App zeigt Änderungen nach kurzer Zeit automatisch an (spätestens nach dem nächsten Öffnen oder „Aktualisieren“).

| Was | Wo pflegen | So geht's |
|---|---|---|
| **Termine** | Google Kalender „Frankonia-Brunonia“ | Termin wie gewohnt anlegen, Mitglieder-Gruppe als Gast hinzufügen (oder Automatik, B4). Die Kategorie errät die App aus dem Titel (Kneipe, Convent, Vortrag, Stammtisch …). Optional je eine eigene Zeile in die Beschreibung: `Kategorie: Kneipe`, `Kleidung: Vollcouleur`, `Pflichttermin` |
| **News** | In der App: Neuigkeiten → **„News schreiben“** (nur Admins und Redaktion, siehe Optionen) – mit Kategorie, „oben anheften“ und Foto vom Handy. Mit **„Im Chat ankündigen“** geht zusätzlich eine Nachricht mit Link in einen Chat-Raum, in dem du bist – wer die App „Google Chat“ hat, bekommt dann eine Benachrichtigung. Bearbeiten und löschen kann jeder nur seine eigenen. Zusätzlich weiterhin möglich: Tabelle „News“ | Neue Zeile in der Tabelle: *Titel*, *Text* (Absätze, `**fett**`, Links möglich), *Datum*, *Kategorie*; *Bild* = Link zu einem Bild in Google Drive; *Angeheftet* = `ja` hält die Meldung oben; *Gelöscht* = `ja` blendet sie aus. Die *ID* ist ein beliebiges eindeutiges Kürzel (z. B. `n12`) |
| **Adressen, Geburtstage** | Tabelle „Adressverzeichnis“ | Zeilen ergänzen oder korrigieren; Geburtstag als Datum (z. B. `03.04.1970`). Die nächsten drei Geburtstage erscheinen auf der Startseite. Mitglieder prüfen ihre Angaben unter „Mein Profil“ und melden Änderungen dort mit dem Knopf „Adressänderung per E-Mail mitteilen“; Abweichungen kommen als vorbereitete E-Mail an das Postfach für Adressänderungen, der Schriftwart übernimmt sie hier. Damit die App jemanden zuordnet, sollte die Spalte *E-Mail* das Google-Konto der Verbindung enthalten (sonst wird über den Namen gesucht) |
| **Bundesbote** | Drive-Ordner des Bundesboten | PDF hochladen, am besten mit Dateiname `JJJJ-N Titel.pdf`, z. B. `2026-2 Bundesbote SoSe 2026.pdf` (Jahr, Nummer der Ausgabe im Jahr). Die App zeigt immer eine Seite; Doppelseiten im PDF (Querformat-Seiten, z. B. aus Scans) teilt sie selbst in zwei Einzelseiten. Jahresordner (`2019/…`, auch `Archiv/2003/…`, bis zwei Ebenen tief) sind möglich; fehlt das Jahr im Dateinamen, zählt der Ordner, „Nr. 3“ oder „Heft 3“ im Namen gilt als Nummer. Die Reihenfolge richtet sich allein nach dem Dateinamen (Datum wie `… 26.11.2025` oder `… 20251126`, Jahr und Nummer wie `2026-2 …`, `… 2-2026`, `…_2026_02`, Monat bzw. Jahreszeit wie `März 2026`, sonst die Zahlen im Namen), nicht nach dem Datum des Hochladens. Neueste Ausgabe steht oben |
| **DS-Zeitung** | Drive-Ordner der DS-Zeitung – oder automatisch mit `DsZeitung.gs` (B6) | Mit dem Skript (B6) landen neue Ausgaben von der Website der Deutschen Sängerschaft von selbst im Ordner. Von Hand: PDF hineinlegen, am besten mit Dateiname `JJJJ-N DS-Zeitung.pdf`, z. B. `2026-2 DS-Zeitung.pdf`; Jahresordner gehen auch. Die Reihenfolge richtet sich wie beim Bundesboten nach dem Dateinamen (auch `DS-Zeitung 2-2026.pdf` oder `DS-Zeitung März 2026.pdf`), nicht nach dem Datum des Hochladens. Den Ordner für die Mitglieder (Domain bzw. Gruppe) als **Betrachter** freigeben. Freiwillig – ohne Ordner ist die DS-Zeitung in der App ausgeblendet. |
| **Liedermappe** | Drive-Ordner der Liedermappe | Noten als **PDF** oder Bild (JPG, PNG) hineinlegen, am besten mit Liednummer vorn: `012 Gaudeamus igitur.pdf` (auch `12 - Titel`, `Nr. 12 Titel`). Unterordner werden zu Rubriken (`Kommerslieder/…`, bis drei Ebenen tief). Laufen die Nummern durch die ganze Mappe, zeigt die App eine Liste nach Nummer; fängt jede Rubrik wieder bei 1 an, gliedert sie nach Rubriken. Die Beschreibung einer Datei in Drive erscheint als Untertitel. Andere Dateien (Word, MuseScore, iPhone-Fotos im HEIC-Format) zeigt die App nicht an – bitte als PDF bzw. JPG ablegen. Querformat-Seiten bleiben ganz |
| **Fotos** | Drive-Ordner „Galerie“ | Pro Anlass einen **Unterordner** anlegen, Name `JJJJ-MM-TT Name` (Tag, wenn bekannt, sonst `JJJJ-MM Name`), z. B. `2026-06-20 133. Stiftungsfest`, am besten im Jahresordner der Zeitachse: `Chronik/2026/2026-06-20 133. Stiftungsfest` (E59). Auch andere Ordner gehen (`Bundesdias/1963/Chargia`, bis drei Ebenen tief); in der App wählt jeder „Alben“ (Zeitachse nach Jahren, neueste zuerst, Sammlungen ohne Datum zuletzt) oder „Ordner“. Fotos direkt im Galerie-Ordner erscheinen als Album „Allgemein“; Kameranamen wie `IMG_2041` und Zufallsnamen aus Messengern (`35fc67f2-4a98-…`) blendet die App aus (E69). Fotos der Mitglieder kommen über „Fotos hochladen“ in den Upload-Ordner (E46) – von dort regelmäßig einsortieren, am einfachsten mit `python tools/fotos_einsortieren.py` (Ablage im Explorer eingebunden; `plan` baut Kontaktbögen und einen Plan je Tag, `auswahl` behält ein Foto je Motiv und legt kleine Anlässe ins Semester-Album, Unpassendes kommt auf die Sperrliste, `move` verschiebt; iPhone-Fotos (HEIC) kommen dabei als JPG in die Galerie, weil Google Drive für HEIC nicht verlässlich Vorschaubilder erzeugt – dafür einmal `pip install pillow-heif`, E67; siehe ENTWICKLUNG.md, Werkzeuge). Faustregel (E60): je Jahr höchstens etwa sechs Alben – ein eigenes Album ab 15 Fotos, sonst „JJJJ-04 Sommersemester JJJJ“ bzw. „JJJJ-10 Wintersemester JJJJ-JJ“; keine Oben-ohne-Fotos, kein Cannabis, keine erkennbar stark Betrunkenen. Doppelte und Aussortiertes landen in „Archiv/Nicht in der Galerie“, Rohscans und Leeres ebenfalls im Ordner „Archiv“ neben der Galerie, nicht in der App. Videos bleiben in ihrem Album: MP4 und MOV spielt die App direkt ab (E62), ältere Formate wie AVI, MPG oder WMV nur über den Link in Google Drive |
| **Papierpost** | In der App: Mehr → Einstellungen → **Papierpost** | Mitglieder geben an, ob sie den **Bundesboten** noch auf Papier brauchen (bis 2026-10-30 auch das Semesterprogramm; alte Angaben dazu zählen nicht mehr). Der Text sagt dazu: Zurzeit wird der Bundesbote aus logistischen Gründen noch an alle verschickt, die Angabe zeigt erst einmal, wer ihn künftig nicht mehr gedruckt braucht. Admins sehen über „Abbestellungen ansehen“ (Seite `#/papierpost`), wer abbestellt hat, und können die Liste kopieren (E44) |
| **Chat** | In der App oder in Google Chat | Jedes Mitglied kann in der App private Nachrichten schreiben („Nachricht“ im Profil, „Neue Nachricht“), Gruppen gründen („Neue Gruppe“) und in Gruppen und Räumen, in denen es ist, Personen hinzufügen. Die App zeigt alle Unterhaltungen, in denen man Mitglied ist. „Aktivenvorstand/Altherrenvorstand kontaktieren“ öffnet die Gruppe mit den unter Optionen eingetragenen Personen (E45); Bundesbrüder sehen dort auch den Hinweis auf die WhatsApp-Gruppen |
| **Profile** | jedes Mitglied selbst | In der App unter Mehr → Mein Profil (u. a. Tätigkeit und „Das kann ich jüngeren Bundesbrüdern anbieten“). Foto und Name im eigenen Google-Konto. Profile sind bewusst getrennt vom Adressverzeichnis (siehe ENTSCHEIDUNGEN.md, E7) |

---

## Fragen zur Google-Anmeldung (OAuth)

**Wer richtet was ein?** Ein Admin des Workspace legt einmal das Cloud-Projekt mit dem OAuth-Client an (Zielgruppe „Intern“) und gibt die App in der Admin-Konsole frei. Danach melden sich die Mitglieder mit ihren eigenen Konten an. Die App arbeitet dann **mit den Rechten des jeweiligen Mitglieds**: Wer auf Kalender, Tabellen und Ordner nur Leserechte hat, kann über die App auch nur lesen.

**Verändert die OAuth-Freigabe selbst etwas im Workspace?** Nein. Der OAuth-Client ist nur die „Ausweiskarte“ der App bei Google; er ändert keine Daten und keine Einstellungen. Meldet sich ein Mitglied an, darf die App in seinem Namen höchstens das, was die angefragten Berechtigungen **und** seine eigenen Rechte erlauben:
- Termine ansehen und im eigenen Kalender antworten (`calendar.events`),
- Dateien ansehen (`drive.readonly`) und nur von der App selbst angelegte Dateien bearbeiten (`drive.file`),
- das Verzeichnis lesen (`directory.readonly`) sowie Chat-Unterhaltungen lesen, eigene Nachrichten schreiben, Direktnachrichten und Gruppen anlegen und Personen hinzufügen (`chat.*`, E30). Räume löschen oder umbenennen und Mitglieder entfernen sperrt der Schreibschutz.

Zugriff auf E-Mails, fremde Dateien oder Einstellungen gibt es nicht. Zusätzlich sperrt der Schreibschutz im Code alles, was nicht eigene Daten betrifft. Nur wer in der Einrichtung einen neuen Kalender anlegen lässt (Admins), erteilt einmalig zusätzlich „Kalender verwalten“.

**Kann man die Freigabe zurücknehmen?** Ja, jederzeit:
- **jedes Mitglied für sich:** in der App unter Einstellungen → „Zugriff widerrufen“ oder unter <https://myaccount.google.com/connections>;
- **der Admin für alle:** Admin-Konsole → Sicherheit → Zugriffs- und Datenkontrolle → API-Steuerung → App-Zugriff verwalten → App sperren, oder in der Google Cloud Console den OAuth-Client bzw. das ganze Projekt löschen.

Die App erhält keine dauerhaften Schlüssel (kein Refresh-Token). Ein bereits ausgegebener Zugangsschlüssel endet spätestens nach einer Stunde.

**Braucht die App einen für Mitglieder beschreibbaren Ordner?** Nein. Gemeinsame Ordner und Tabellen sind für Mitglieder nur lesbar. Was ein Mitglied selbst speichert (Profil, Forumsbeiträge, Zusagen ohne Einladung, Datenschutz-Einwilligung), legt die App in einem eigenen kleinen Ordner in **seinem eigenen** Google Drive an. Voraussetzung ist, dass Google Drive für die Mitglieder eingeschaltet ist und Freigaben innerhalb der Organisation erlaubt sind (B2). Die Einwilligungsliste schreibt nur das Konto der Verantwortlichen.

---

## Teil D – Datenschutz und Einwilligungen

### Was die Mitglieder sehen

Beim **ersten Öffnen** der App erscheint die Datenschutzerklärung mit zwei Einwilligungen und der Frage nach der Sichtbarkeit. Alle drei sind getrennt und jeweils mit **Ja** oder **Nein** zu beantworten:

1. **Nutzung zu vereinsüblichen Zwecken** – Einladungen und Rundschreiben, Zusendung des Bundesboten, Glückwünsche zu Geburtstagen und Jubiläen (auch auf der Startseite der App), internes Mitglieder- und Adressverzeichnis, Fotos und Berichte von Veranstaltungen (Galerie, Zeitung, Chronik), Kontaktpflege zwischen Aktiven und Alten Herren, Archiv.
2. **Weitergabe an die Deutsche Sängerschaft (DS)** – zur Kontaktaufnahme, zum Versand der Verbandszeitung, zur Bestimmung des DS-Beitrags und für allgemeine verbands- und vereinsbezogene Zwecke.
3. **Sichtbarkeit in der Mitgliederliste der App** (E40) – bei „Nein“ fehlt das Mitglied in der Mitgliederliste und als Profilseite, sein Profil ist nicht mehr freigegeben. Im **Google-Verzeichnis** (Adressvorschläge in Gmail, Kontakte) ändert sich dadurch nichts: Dort blendet nur ein Super-Admin jemanden aus (Admin-Konsole → Verzeichnis → Nutzer → Person → Nutzerinformationen → *Verzeichnisfreigabe*). Wer „Nein“ gewählt hat, zeigt die Übersicht unter **Mehr → Datenschutz → Einwilligungen aller Mitglieder** mit dem Filter „Nicht sichtbar“; die Sammeltabelle hat dafür die Spalte „Sichtbar in der App“.

Die Mitgliederliste zeigt nur, wer die App schon genutzt (die Abfrage gespeichert) hat (E65); die übrigen Konten erscheinen dort nicht – über die Geburtstage und das Adressverzeichnis lassen sie sich in die App einladen (E58).

Erst nach der Entscheidung geht es in die App. Alles ist freiwillig; auch mit „Nein“ funktioniert die App ganz normal. Unter **Mehr → Datenschutz** kann jedes Mitglied seine Entscheidung jederzeit ändern oder widerrufen und sieht seine bisherigen Entscheidungen. Die Erklärung ist auch ohne Anmeldung lesbar (Link auf der Anmeldeseite und unten in jeder Seite).

> **Wichtig:** Die Texte sind ein **Muster** (`js/lib/datenschutz.js`) und ersetzen keine Rechtsberatung. Bitte vom Vorstand bzw. Datenschutzbeauftragten prüfen lassen. Was für die Mitgliedschaft nötig ist (Mitgliederverwaltung, Beiträge, Einladungen zu Conventen), beruht laut Erklärung auf der Satzung und hängt nicht von der Einwilligung ab.

### Einstellungen

Unter **Einrichtung → Optionen → Datenschutz**. Verantwortlicher, Anschrift, Kontakt, Dachverband und Fassung landen im öffentlichen `config.js` unter `datenschutz` – die Datenschutzerklärung ist auch ohne Anmeldung lesbar. „Wer darf die Einwilligungen sehen?“ (`empfaenger`) steht in der privaten Konfiguration:

| Feld | Bedeutung |
|---|---|
| Verantwortlicher (Verein) | Name des Vereins, z. B. „Sängerschaft Frankonia-Brunonia e. V.“ |
| Anschrift, E-Mail | Pflichtangaben in der Erklärung; fehlen sie, zeigt die App Admins einen Hinweis |
| Wer darf die Einwilligungen sehen? | einzelne E-Mail-Adressen, z. B. Vorsitzender und Schriftwart; leer = die Admins. **Keine Gruppe**, damit die Liste vertraulich bleibt |
| Dachverband | Standard „Deutsche Sängerschaft (DS)“ |
| Fassung | Wenn ihr die Einwilligungstexte ändert, die Fassung erhöhen (z. B. auf 2): Dann fragt die App alle Mitglieder beim nächsten Öffnen erneut |

### Wo und wie die Rückmeldungen gespeichert werden

- **Beim Mitglied:** Jede Entscheidung landet als kleine Datei *„Datenschutz-Einwilligung (Mitglieder-App).json“* im **eigenen** Google Drive des Mitglieds. Darin stehen die Entscheidung, Datum und Uhrzeit, Fassung, eine Prüfsumme des Wortlauts, das Gerät und die bisherigen Entscheidungen. **Inhaber und Änderungszeit setzt Google selbst** – so ist nachvollziehbar, dass die Erklärung wirklich von diesem Google-Konto kam. Lesen dürfen die Datei nur das Mitglied und die Datenschutz-Verantwortlichen; ändert sich die Liste der Verantwortlichen, passt die App die Freigabe beim nächsten Öffnen an.
- **Gesammelt:** Die vertrauliche Tabelle **„Einwilligungen (vertraulich)“** liegt im Drive der Person, die die Einrichtung gemacht hat, außerhalb des freigegebenen Ordners. Sie hat drei Blätter:
  - **Stand** – je Mitglied die aktuelle Entscheidung, mit Link zur Nachweis-Datei; Mitglieder ohne Rückmeldung stehen mit „keine Rückmeldung“ darin.
  - **Verlauf** – jede einzelne Erklärung und jeder Widerruf mit Zeitpunkt. Es wird nur ergänzt, nie überschrieben.
  - **Fassungen** – der genaue Wortlaut jeder Fassung mit Prüfsumme.
- **Wer schreibt die Tabelle?** Nur das Konto, dem sie gehört:
  - automatisch, sobald dieses Konto die App öffnet (höchstens alle 15 Minuten),
  - per Knopf unter **Mehr → Datenschutz → Einwilligungen aller Mitglieder → „Jetzt abgleichen“**,
  - und auf Wunsch **stündlich** mit dem Skript [`apps-script/Einwilligungen.gs`](../apps-script/Einwilligungen.gs) (5 Minuten Einrichtung, Anleitung oben in der Datei).

  Die anderen Verantwortlichen sehen die Übersicht in der App und können die Tabelle lesen.
- Gibt es noch keine Tabelle (z. B. weil vorhandene Dateien verbunden wurden), legt ein Verantwortlicher sie unter **Mehr → Datenschutz → Einwilligungen aller Mitglieder** mit einem Klick an. Danach die ID in der Einrichtung bei „Tabelle Einwilligungen“ eintragen und „Einstellungen in Google Drive speichern“.
- **Empfehlung:** `Einwilligungen.gs` einrichten. Dann ist die Tabelle spätestens nach einer Stunde aktuell, auch wenn niemand die App öffnet. Für kürzere Abstände im Skript `everyHours(1)` durch `everyMinutes(15)` ersetzen.
- **Wechsel der Verantwortlichen** (z. B. neuer Vorstand):
  1. Unter „Wer darf die Einwilligungen sehen?“ die neuen Personen eintragen und „Einstellungen in Google Drive speichern“. Die Freigaben der einzelnen Einwilligungen passen sich an, sobald die Mitglieder die App öffnen.
  2. Die Tabelle in Google Drive auf die neue Person übertragen (Freigeben → Eigentümer übertragen).
  3. Dort `Einwilligungen.gs` einrichten. Die App selbst darf eine übertragene Tabelle nicht beschreiben (Google-Recht `drive.file` gilt nur für den, der sie mit der App angelegt hat), das Skript schon.

  Alternativ legt die neue Person in der App eine neue Liste an; die alte bleibt dann als Archiv mit dem bisherigen Verlauf erhalten.
- **Nachweis bleibt erhalten:** Was einmal im Blatt „Verlauf“ steht, bleibt dort, auch wenn ein Mitglied später seine Datei löscht oder austritt.

### Was tun mit einem „Nein“?

Die App setzt die Entscheidung nicht selbst um: Gemeinsame Daten ändert sie ja nicht. Der Vorstand sieht im Blatt „Stand“, wer wie entschieden hat, und handelt entsprechend, zum Beispiel:
- **Nein zu vereinsüblichen Zwecken:** Geburtstag nicht im Adressverzeichnis führen bzw. nicht veröffentlichen, auf Fotos verzichten, nicht im internen Verzeichnis zeigen (soweit nicht für die Mitgliedschaft nötig).
- **Nein zur Weitergabe an die DS:** Daten nicht an die DS melden bzw. dort löschen lassen.

---

## Wie funktionieren die Zu- und Absagen?

- **Eingeladen** (Mitglieder-Gruppe oder einzeln als Gast im Termin): Die App setzt die ganz normale Google-Antwort „Ja / Vielleicht / Nein“ **im eigenen Kalender**, inklusive Anzahl mitgebrachter Gäste und Kommentar. Google überträgt die Antwort an den Termin, genau wie beim Antworten in Google Kalender. Umgekehrt zeigt die App Antworten an, die jemand direkt in Google Kalender gibt.
- **Nicht eingeladen:** Zu- und absagen geht trotzdem. Die App speichert die Antwort (mit Gästen und Kommentar) als kleine Datei im eigenen Google Drive des Mitglieds, für die anderen Mitglieder nur lesbar; unter „Wer kommt?“ erscheint sie zusammen mit den Kalender-Antworten. Im Google Kalender des Organisators ist sie nicht zu sehen. Am Termin selbst ändert die App nichts.

Jeder Termin enthält in der Beschreibung den Link `…/#/termin/<ID>`, auch in exportierten Kalendern. Ein Tipp darauf öffnet die App direkt beim Termin (nach ggf. Anmeldung).

---

## Schreibschutz

Die App ist so gebaut, dass Mitglieder damit **nichts außer ihren eigenen Daten** ändern können, weder absichtlich noch aus Versehen:

1. **Google-Freigaben:** Kalender, Tabellen und Ordner sind für die Mitglieder nur lesbar.
2. **Berechtigungen beim Anmelden:** Die App fragt für Google Drive nur „Dateien ansehen“ (`drive.readonly`) und „von dieser App angelegte Dateien“ (`drive.file`) an, für Google Tabellen gar keine Schreibberechtigung. Fremde Dateien kann sie damit technisch nicht ändern, auch nicht im Konto eines Admins.
3. **Sperre im Code** (`js/google/guard.js`): Jede ändernde Anfrage wird vor dem Absenden geprüft. Erlaubt sind nur:
   - die eigene Antwort auf einen Termin, nur im eigenen Kalender und nur die Teilnehmerliste;
   - eigene Dateien, die die App im eigenen Drive angelegt hat (Profil, Forumsbeiträge, Zusagen ohne Einladung, Einwilligung, Sichtbarkeit, Papierpost-Wahl, Push-Anmeldung, Chat-Hinweise für Push), und deren Lese-Freigaben;
   - eigene Chat-Nachrichten, neue Unterhaltungen nur mit Personen und das Hinzufügen von Personen;
   - für die Datenschutz-Verantwortlichen: die **eigene**, von der App angelegte Einwilligungsliste.

   Alles andere wird blockiert. Die Meldung beginnt dann mit „Schreibschutz:“.
4. **Wer etwas geschrieben hat**, liest die App aus dem Dateieigentümer bei Google. Das kann niemand fälschen; fremde Beiträge und Einwilligungen erscheinen deshalb nie als eigene.

Ausnahme ist **„Fehlendes neu anlegen“** in der Einrichtung: nur für Admins, nur auf ausdrücklichen Klick, nur für das, was noch nicht eingetragen ist, und nur neue Dateien im eigenen Drive. Verbundene (vorhandene) Dateien werden dabei weder verändert noch neu freigegeben. Die Einrichtungsseite prüft die Verbindung ausschließlich lesend; sie warnt u. a. vor „Jeder mit dem Link“, vor Bearbeitungsrechten für Gruppe oder Domain und davor, dass die Einwilligungsliste versehentlich für eine Gruppe oder Domain freigegeben ist.

Der automatische Test `tests/google-mock.html` spielt alle Funktionen gegen einen Nachbau der Google-Schnittstellen durch. Er versucht dabei gezielt, gemeinsame und fremde Daten zu ändern, und prüft, dass jeder dieser Versuche blockiert wird, bevor etwas an Google gesendet wird.

---

## Häufige Fehlermeldungen

| Meldung | Ursache | Lösung |
|---|---|---|
| `redirect_uri_mismatch` | Die Adresse der App ist nicht als Weiterleitungs-URI eingetragen | Exakt die Adresse aus der Einrichtungsseite (mit `/` am Ende) beim Client eintragen |
| `access_denied` / „Zugriff blockiert“ | Konto ist kein Testnutzer (Teil A) bzw. App nicht vertrauenswürdig (Teil B) | Testnutzer eintragen bzw. App in der Admin-Konsole freigeben |
| „Google-Schnittstelle nicht aktiviert“ | Eine API fehlt im Cloud-Projekt | Die fünf Schnittstellen aus A2 aktivieren |
| „Kein Zugriff“ bei Tabellen, Kalender oder Ordnern | Freigabe fehlt | In Google Drive bzw. in den Kalender-Einstellungen für die Gruppe als „Betrachter“ freigeben |
| „Schreibschutz: …“ | Die App sollte etwas Gemeinsames ändern; das ist absichtlich gesperrt | Direkt bei Google pflegen (Teil C) |
| „Die Einwilligungsliste führt das Konto …“ | Die Tabelle gehört einer anderen Person | Normal: nur deren Konto aktualisiert sie (oder ihr Apps-Script) |
| Verantwortliche sehen keine Einwilligungen | Sie stehen nicht unter „Wer darf die Einwilligungen sehen?“ bzw. sind keine Admins | Eintragen, „Einstellungen in Google Drive speichern“; die Freigaben passen sich beim nächsten Öffnen der Mitglieder an |
| Profil oder Beitrag anderer nicht sichtbar | Freigabe innerhalb der Organisation ist in der Admin-Konsole gesperrt | Drive-Freigabe innerhalb der Organisation erlauben (B2) |
| „Chat braucht Google Workspace“ | Privates Konto | Normal im Prototyp, Chat geht nur mit Workspace |
| „Mitgliederliste unvollständig“ (ein Konto sieht andere, ein anderes nicht) | Diesem Konto fehlt die Berechtigung für das Verzeichnis (bei der Anmeldung abgewählt oder nie erteilt) | Auf der Mitglieder-Seite „Berechtigung erteilen“ bzw. ab- und wieder anmelden und alle Häkchen setzen; danach ggf. Mehr › Einstellungen › „Zwischenspeicher leeren“ |
| Chat: 403 / „Chat app not found“ | Chat-API-Konfiguration fehlt | B1 Schritt 4 |
| Chat: „Antworten noch nicht möglich“ (auch beim Bierjungen und bei „Nachricht“ im Profil) | Nachrichtenanfrage noch nicht angenommen, weil die andere Person zuerst geschrieben hat (oder Chat-Apps gesperrt – dann steht das in der Meldung) | In Google Chat annehmen; dauerhaft B2 („Chateinladungen automatisch annehmen“) |
| Chat: „Google Chat für dein Konto nicht verfügbar“ | Chat für dieses Konto aus, keine Lizenz oder Konto ganz neu | Admin-Konsole: Nutzer → Apps/Lizenzen bzw. Google Chat → Dienststatus |
| Push: Mitteilungen bleiben aus (ganz oder nur für den Chat), ein Thema „bleibt nicht gespeichert“ | Auslöser `chatSenden` fehlt (nach neuem `Push.gs` kein „einrichten“), Gerät beim Push-Dienst abgemeldet, Thema auf einem anderen Gerät gewählt (Themen gelten je Gerät), Empfänger-Adresse ohne angemeldetes Gerät (z. B. Alias statt Konto) | Im Push-Skript direkt nach einer Testnachricht aus der App **„diagnose“** ausführen (Protokoll: Auslöser, Geräte je Mitglied mit Themen, Empfänger ohne Gerät); fehlt ein Auslöser → „einrichten“; Gerät nicht erreichbar → in der App Push aus- und wieder einschalten |
| „App-Einstellungen nicht erreichbar“ (Anmeldeseite) | Die private Konfiguration ist für dieses Konto nicht lesbar: falsche `privateConfigId` in `config.js`, Datei gelöscht oder nicht für die Domain freigegeben | Einrichtung → „Verbindung prüfen“; Datei für die Domain als „Betrachter“ freigeben (macht „Einstellungen in Google Drive speichern“) |
| „App-Einstellungen fehlerhaft“ (Anmeldeseite) | Die Prüfung beim Start fand Fehler, z. B. falscher Wert, keine Admins oder die Datei gehört keinem Admin | Datei korrigieren (Einrichtung → speichern). Geräte mit einem früher geprüften Stand arbeiten so lange damit weiter |
| Neue Version erscheint nicht | Handy hat alte Version zwischengespeichert | App schließen und neu öffnen; es erscheint „Neue Version verfügbar → Neu laden“ |

## Private Konfiguration (config_private.json, E43)

Im öffentlichen `config.js` (GitHub, für jeden im Internet lesbar) steht nur, was vor der Anmeldung gebraucht wird: `googleClientId`, `workspaceDomain`, `privateConfigId` (Drive-ID der privaten Datei), `demoErlaubt`, `appName` und die Angaben der Datenschutzerklärung (`datenschutz.verein`, `anschrift`, `email`, `dachverband`, `dachverbandKurz`, `fassung`, `stand`). Alles andere – Admins, Redaktion, Kalender-, Tabellen- und Ordner-IDs, Gruppen, Links, Postfach für Adressänderungen, `datenschutz.empfaenger` … – liegt in `config_private.json` in Google Drive.

- **Anlegen und ändern:** Einrichtung → „Einstellungen in Google Drive speichern“. Die Datei liegt in deiner „Meine Ablage“ und ist für die Domain nur lesbar (ohne Suche). Nur ihr Inhaber kann sie über die App ändern; ein anderer Admin legt sonst eine eigene an (dann neue `privateConfigId` in `config.js`).
- **Von Hand:** Datei herunterladen, bearbeiten (JSON, z. B. mit einem Texteditor) und in Drive über „Versionen verwalten → Neue Version hochladen“ ersetzen – so bleibt die ID gleich. Eine Vorlage mit allen Schlüsseln ist `config_private.beispiel.json` im Repository. Anmerkungen gehen als Schlüssel mit „_“ am Anfang (z. B. `"_hinweis"`).
- **Prüfung beim Start:** Die App liest die Datei nur als JSON (kein Programmcode) und prüft jeden Wert. Sie gilt nur, wenn sie **einem Admin gehört** (Inhaber laut Google). Bei Fehlern nutzt die App den zuletzt geprüften Stand auf dem Gerät; ohne ihn erklärt die Anmeldeseite den Fehler. Unbekannte oder öffentliche Schlüssel ignoriert sie mit einem Hinweis in „Verbindung prüfen“.
- **Freigabe:** nur „Betrachter“ für die Domain. Wer sie bearbeiten darf, steuert die App für alle – die Prüfung warnt davor und vor „Jeder mit dem Link“.
- **Offline:** Die App merkt sich den zuletzt geprüften Stand auf dem Gerät; „Abmelden“ löscht ihn.

## Zusätzliche Einstellungen (optional)

Neben den Werten aus der Einrichtung kann die private Konfiguration (`config_private.json`, in JSON-Schreibweise) diese Einstellungen anpassen (hier gekürzt):

```js
adminGruppen: { adressen: ['aktivenvorstand@…', 'altherrenvorstand@…'] }, // Gruppen mit Admin-Rechten (B9, E72); den Rest trägt apps-script/Vorstand.gs ein
datenschutz: { empfaenger: ['vorstand@…'] },   // wer die Einwilligungen sieht (Name, Anschrift, Fassung: im öffentlichen config.js)
adressaenderung: 'adressaenderung@frankonia-brunonia.de', // Empfänger für Adressänderungen aus „Mein Profil“
zugangsdaten: 'ahv@frankonia-brunonia.de',   // Postfach für Zugangsdaten – steht in der vorbereiteten Einladung in die App (Startseite › Geburtstage › Person ohne Konto, E58)
vorstand: { aktive: ['senior@…'], altherren: ['ahv@…'] }, // Knöpfe „… kontaktieren“ im Chat (E45); leer = kein Knopf
galerieUploadOrdnerId: '1AbC…',                  // Ordner für „Fotos hochladen“ (E46); für die Mitglieder bearbeitbar freigeben
push: { konto: 'vorstand@…', schluessel: 'B…' }, // Push-Mitteilungen (E50): Konto, in dem Push.gs läuft, und dessen öffentlicher Schlüssel
forum: { aktiv: false },                         // Forum ausblenden
profilBearbeiten: false,                         // keine eigenen Profilangaben (nur Adressverzeichnis + Google-Konto)
chat: { aktiv: false },                          // Chat ausblenden
chat: { aktiv: true, newsRaum: 'spaces/AAAA…' }, // vorgeschlagener Raum für „Im Chat ankündigen“ (ID aus der Adresse des Raums)
statusOptionen: ['Fux', 'Aktiver Bursche', 'Inaktiver Bursche', 'Alter Herr', 'Ehrenmitglied', 'Verkehrsgast', 'Chordame', 'Chormitglied'],
statusGruppen: { Aktivitas: ['Fux', 'Aktiver Bursche', 'Inaktiver Bursche'], …, Chor: ['Chordame', 'Chormitglied'] }, // Filter in „Mitglieder“; „Bursch“ im Adressverzeichnis zählt wie „Bursche“
terminKategorien: [{ name: 'Kneipe', farbe: '#88bb2a', googleFarbe: '10' }, …],
forumKategorien: ['Allgemeines', 'Aktivitas', …],
newsKategorien: ['Allgemein', 'Aktivitas', …],
ausgeblendeteKonten: ['info@…', 'kasse@…'],      // Funktionskonten nicht als Mitglied zeigen
gruppen: { adressen: { chordamen: 'chordamen@…', … }, ohne: { galerie: ['chordamen', 'gaeste'], … } }, // Gruppen (E41): „ohne“ hakst du in der Einrichtung an (E52)
links: [{ titel: 'Wiki', url: 'https://…' }],   // weitere Links im Schnellzugriff und unter „Mehr“ (nur https; symbol optional, z. B. 'book')
```

Im öffentlichen `config.js`:

```js
demoErlaubt: false,                              // Demo-Knopf auf der Anmeldeseite ausblenden
debug: { privateConfigFile: 'config_private.json' }, // nur auf localhost: private Konfiguration aus einer lokalen Datei (steht in .gitignore)
```
