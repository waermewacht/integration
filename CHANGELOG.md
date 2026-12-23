# Changelog

## Unveröffentlicht

### Geändert

- **Heizkurve (gemessen): graue Punkte erklärt.** Mit dem Abschnitt „Heizkurve prüfen“ heißen graue Punkte in der Legende jetzt „Heiztage: noch kein Urteil“ statt nur „Heiztage“. Grau heißt nicht, dass die Kurve dort nicht passt: In diesem Temperaturbereich fehlen nur noch Heiztage mit Raumdaten. Ohne den Abschnitt bleibt es bei „Heiztage“. (danke an suedschwede und petdenni, simon42-Forum)
- **Heizstab und eigener Wärmezähler: Das Häkchen ist leichter zu finden.** Misst dein Wärmezähler den Heizstab nicht mit, gehört in den Einstellungen das Häkchen „Wärme des Heizstabs dazuzählen“ gesetzt; das war gut versteckt. Mit einem Heizstab-Zähler und einem eigenen Wärmezähler sagt die Übersicht oben im Zahnrad jetzt in einer eigenen Zeile, ob die Wärme mitzählt und wo das Häkchen ist. Auch die Hilfe an den Heizstab-Feldern nennt es. An der Berechnung ändert sich nichts. (danke an @Ralf18225)

## 0.30.1 – 2026-12-21

### Behoben

- **Zweiter Eintrag für dieselbe Wärmepumpe.** Eine per Vorlage gefundene Wärmepumpe ließ sich nur einmal einrichten, auch wenn der erste Eintrag längst eigene Zähler nutzt. Jetzt geht ein zweiter Eintrag, etwa um die Werte des Herstellers mit deinem Wärmemengenzähler zu vergleichen. Liest schon ein Eintrag denselben Zähler, kommt nur ein Hinweis: Unverändert noch einmal absenden legt den zweiten trotzdem an. (danke an @Ralf18225)

## 0.30.0 – 2026-12-21

### Neu

- **Vorlage für Wolf-Wärmepumpen (CHA) über Wolf SmartSet (beta).** Wärmewacht findet eine Wolf CHA, die über die Integration „Wolf SmartSet Service“ (`wolflink`) eingebunden ist, und füllt Wärme je Betriebsart, Kompressor (Verdichterfrequenz), Betriebsart samt Abtauen, Temperaturen, Durchfluss und Anlagendruck aus. Einen Stromzähler liefert Wolf nicht: Trag unter „Weitere Felder“ einen eigenen Zähler als „Strom Kompressor gesamt“ ein, etwa einen Shelly oder einen Helfer „Integral“ aus „Leistungsaufnahme (WP + EHZ)“. Abgeleitet aus dem Quellcode, noch an keiner echten Anlage bestätigt. (danke an @AlexJacu)

### Geändert

- **„Kompressor läuft“ versteht auch „ein“ und „aus“.** Ein Sensor mit diesen Zuständen (etwa „Verdichter“ von Wolf SmartSet) wurde bei der Einrichtung als Status-Text abgelehnt. Jetzt zählt „ein“ als Lauf und „aus“ als Stillstand.

## 0.29.1 – 2026-12-20

### Behoben

- **Eigene Zuordnung: „Standby“ heißt jetzt „aus“.** Wer eine Betriebsart von Hand zuordnet, deren Sensor „Standby“ meldet (etwa den Energy Manager State von myVAILLANT neben eigenen Zählern), bekam diesen Zustand als „sonstige“ gezählt: Der Strom blieb beim zuletzt erkannten Modus, und der Befund „Auffällige Statusmeldungen“ konnte anschlagen. Jetzt versteht Wärmewacht „Standby“ als „aus“. (danke an @Ralf18225)

## 0.29.0 – 2026-12-20

### Neu

- **Vaillant: Starts.** Die Vorlage „Vaillant (myVAILLANT)“ nimmt jetzt „On/Off Cycles“ der Wärmepumpe als Startzähler, wenn die Regelung ihn meldet. Damit gibt es die Sensoren „Starts gesamt“, „Starts Saison“ und „Starts pro Jahr“. Bestehende Einträge übernehmen ihn beim nächsten Start von selbst. (danke an @Ralf18225)

### Behoben

- **Vaillant: Heizstab zählt jetzt auch als Wärme.** Bei myVAILLANT enthält die Wärme der Wärmepumpe den Heizstab (Hydraulikstation) nicht, sein Strom drückte deshalb die Arbeitszahlen. Wärmewacht zählt ihn jetzt von selbst auch als Wärme, solange die Wärme aus mypyllant kommt, und rechnet die Zeit vor der Einrichtung einmal neu; die Zeit danach bleibt, wie sie gebucht ist. Mit einem eigenen Wärmemengenzähler entscheidet weiter das Häkchen „Wärme des Heizstabs dazuzählen“. (danke an @Ralf18225)
- **Stillstand ohne Kompressorstatus bei Wärmezählern mit Nachkommastellen.** Strom zählte nur als Lauf, wenn die Wärme seit dem letzten Stromwert gestiegen war. Ein Wärmemengenzähler in 0,1-kWh-Schritten steigt bei kleiner Leistung aber nur alle paar Minuten, viel Laufstrom landete so im Stillstand. Jetzt gilt Strom bis 15 Minuten nach dem letzten Wärmeschritt als Lauf. (danke an @Ralf18225)
- **„Vorlauf bei 0 °C“ ohne Warmwasser-Wärmezähler.** Eine Warmwasserladung ließ die Heizkurve bisher nur weg, wenn es Warmwasser-Wärme gab. Jetzt bleiben auch Stunden mit Warmwasser- oder Kühlstrom draußen; ohne eigenen Wärmezähler fürs Warmwasser zeigt sich eine Ladung nur dort. Das gilt ebenso für den Gütegrad. (danke an @Ralf18225)

## 0.28.0 – 2026-12-20

### Neu

- **Heizstab hinter dem Wärmezähler: neues Häkchen „Wärme des Heizstabs dazuzählen“.** Wärmewacht ging bisher immer davon aus, dass der Wärmezähler die Wärme des Heizstabs mitmisst. Sitzt ein eigener Heizstab im Warmwasserspeicher hinter dem Wärmemengenzähler, fehlte seine Wärme, und die Arbeitszahl fiel zu niedrig aus. Mit dem Häkchen in den Einstellungen unter „Grenzen und Auswertung“ zählt sein Strom auch als Wärme. Es erscheint nur mit einem Heizstab-Zähler; die Zeit vor der Einrichtung rechnet Wärmewacht dabei neu. (danke an @Ralf18225)

## 0.27.2 – 2026-12-20

### Behoben

- **Vaillant mit eigenem Wärme- und Stromzähler: Warmwasser wird jetzt erkannt.** Wer bei der Vorlage „Vaillant (myVAILLANT)“ einen eigenen Wärmemengenzähler und einen eigenen Stromzähler für Heizen und Warmwasser zusammen zugeordnet hatte, bekam alles beim Heizen gebucht: Die Stundenstatistik kennt den Energy Manager State nicht. Jetzt merkt sich Wärmewacht, wie viel jeder Zähler in welcher Betriebsart gestiegen ist, und teilt jede Stunde danach auf. Das gilt ab dem Update; die Zeit davor bleibt beim Heizen. (danke an @Ralf18225)

## 0.27.1 – 2026-12-20

### Behoben

- **„AZ Heizen+WW“ nicht mehr zu niedrig, wenn die Warmwasser-Wärme fehlt.** Wer einen Strom- oder Heizstab-Zähler fürs Warmwasser zugeordnet hatte, aber keinen Wärmezähler, bekam den Warmwasser-Strom ohne die passende Wärme mitgerechnet. Jetzt gibt es „AZ Heizen+WW“ in diesem Fall nicht, ebenso wenig „Wärmekosten je kWh Saison“ und „Ersparnis ggü. altem Kessel Saison“ (sie teilen denselben Strom durch dieselbe Wärme), die Zeile im Bericht und die Kennlinie „Heizen und Warmwasser“. Die Stromkosten bleiben. Das Zahnrad sagt unter „Was fehlt“, warum. Wer die Sensoren schon hatte, sieht sie als „nicht mehr bereitgestellt“ und kann sie löschen, oder ordnet unter *Neu konfigurieren* die Warmwasser-Wärme zu. Gleiches gilt fürs Heizen ohne Wärmezähler. Wärme- und Strom-Sensoren bleiben, wie sie sind. (danke an @Ralf18225)

## 0.27.0 – 2026-12-18

### Bitte prüfen

- **Luxtronik (alpha innotec, Novelan): einmal „Rückblick neu berechnen“ drücken.** Die Zeit vor der Einrichtung bucht Wärmewacht jetzt richtig, siehe „Behoben“. Die Schaltfläche steht auf der Geräteseite der Wärmepumpe unter *Konfiguration* und rechnet die Zeit vor der Einrichtung neu, ohne die Werte seit der Einrichtung zu ändern.

### Behoben

- **Rückblick: Strom, den die Wärmepumpe erst später meldet, zählt nicht mehr als Stillstand.** Luxtronik meldet die eingesetzte Energie nur alle zwei Stunden, bis zu anderthalb Stunden nach der Wärme einer Warmwasserladung. Vor der Einrichtung entschied bisher nur die Wärme derselben Stunde, deshalb landete der Strom vieler Ladungen im Stillstand: An einer echten Anlage waren es in einer Woche 9,5 von 11,9 kWh, die Arbeitszahl Warmwasser dieser Woche lag bei 14 statt 2,85. Jetzt zählt ein Stromschritt als Lauf, wenn seit dem vorigen Schritt Wärme dieser Betriebsart kam (höchstens 2 Stunden zurück), wie schon beim laufenden Zählen. Zähler, die jede Stunde steigen (etwa EMS-ESP), bleiben, wie sie sind. Bestehende Einträge: einmal **Rückblick neu berechnen** drücken; die schon geschriebene Statistik der eigenen Sensoren ändert das nicht.
- **Warmwasser-Ladungen: auch Strom, der bis zu 2 Stunden später kommt, zählt zur Ladung.** Bisher nahm eine Ladung nur, was die Zähler bis 5 Minuten nach ihrem Ende meldeten (2 Stunden nur bei Zählern in ganzen kWh). Bei Luxtronik kommt der Strom bis zu anderthalb Stunden später, „AZ Warmwasser letzte Ladung“ und „AZ Warmwasser-Ladungen 30 Tage“ lagen dadurch zu hoch. Jetzt wartet eine Ladung bis 2 Stunden, wenn ein Warmwasser-Zähler im Lauf üblicherweise nur alle 10 Minuten oder seltener steigt (längstens bis zur nächsten Ladung). Den Abstand lernt Wärmewacht nach ein paar Läufen selbst. Der Wert der letzten Ladung erscheint dann entsprechend später. Schon gespeicherte Ladungen bleiben, wie sie sind; nach 30 Tagen sind sie heraus.
- **Startzähler: Das Formular lehnt Sensoren ab, die keine Starts zählen.** Bisher ließ sich als Startzähler jeder Sensor wählen, auch eine Temperatur; „Starts gesamt“, „Starts Saison“ und „Starts pro Jahr“ zeigten dann falsche Werte. Jetzt nennt das Formular die Entität, wenn sie eine Temperatur, einen Druck, Energie oder Zeit misst. Dasselbe gilt für die Brennerstarts der Gas- und Ölheizung. Wer einen solchen Sensor schon eingetragen hat, wählt unter *Neu konfigurieren* den richtigen Zähler; bei Luxtronik ist das `compressor1_impulses`, den die Integration deaktiviert anlegt.

## 0.26.1 – 2026-12-18

### Geändert

- **Ölheizung: Literzähler mit der Geräteklasse „Gas“ wählbar.** Das Ölformular bietet jetzt auch Zähler in Litern an, die als Gas gekennzeichnet sind, etwa den Sensor „Verbrauch“ von [Fuel Ledger](https://github.com/benep/fuel_ledger). Wer seinen Ölverbrauch damit bucht, wählt ihn als „Öl gesamt“ ([mehr](https://github.com/waermewacht/integration#ölheizung)).

## 0.26.0 – 2026-12-18

### Neu

- **Gas- und Ölheizung: Brennerstarts und Laufzeit je Start.** Unter *Neu konfigurieren* gibt es den eingeklappten Abschnitt „Brenner“ für die Zähler der Brennerstarts und der Brennerlaufzeit (etwa von EMS-ESP oder ViCare; stehen sie am Gerät des Gaszählers, trägt Wärmewacht sie bei der Einrichtung selbst ein). Vier neue Sensoren zeigen Brennerstarts je Tag, Brennerlaufzeit je Tag, Laufzeit je Brennerstart und Starts je Brennerstunde, jeweils als Mittel der letzten 7 Tage. Die Karte „Wärmewacht Gas- und Ölheizung“ zeigt sie zusammen mit einer Tabelle nach Außentemperatur: An milden Tagen taktet jeder Kessel, dessen kleinste Leistung über dem Bedarf liegt. Ein Urteil „zu viele“ gibt es bewusst nicht, weil sich die Richtwerte stark widersprechen ([mehr](https://github.com/waermewacht/integration#brennerstarts)). (danke an R2D2, 41564 und Sylar, simon42-Forum)
- **Ölheizung: Verbrauch aus der Brennerlaufzeit.** Ohne Ölzähler reicht jetzt ein Zähler der Brennerlaufzeit: Im Abschnitt „Brenner“ die Laufzeit und „Öl je Brennerstunde“ (l/h) eintragen, die Ölzähler leer lassen. Wärmewacht rechnet Laufzeit × l/h in Liter um und daraus Heizlast, Heizgrenze und Kosten wie mit einem Ölzähler. Nur für einstufige Brenner. Wer nur einen Brennerkontakt hat (etwa eine Shelly), baut die Zähler mit der Hilfsentität „Verlaufsstatistik“ ([mehr](https://github.com/waermewacht/integration#ölheizung)).

## 0.25.1 – 2026-12-18

### Geändert

- **Preise: Das Formular fragt nach, wenn ein Preis nach der falschen Einheit aussieht:** Strom- und Gaspreis stehen in Cent je kWh, der Ölpreis in Euro je 100 Liter. Wer 0,157 € als 157 eintrug, bekam zehnmal zu hohe Kosten. Liegt ein Preis außerhalb des Üblichen (Strom 1–80 ct/kWh, Gas 1–30 ct/kWh, Öl 20–250 € je 100 l), nennt das Formular den Betrag in Euro und fragt nach; unverändert noch einmal gespeichert, bleibt er. Die Feldbeschreibungen nennen die Einheit jetzt mit Beispiel. Einen falschen Preis einfach korrigieren: Wärmewacht rechnet die Kosten danach auch für die vergangenen Tage neu. (danke an @bogdanioanliviu)
- **Karte „Kosten“: Prozente beim eigenen Strom klarer beschriftet.** Aus „eigen 31 kWh (Heizen 8 %, WW 33 %) · Netz 302 kWh“ wird „eigen 31 kWh · Netz 302 kWh · Eigenanteil Heizen 8 %, WW 33 %“. Gemeint war immer: 8 % des Heizstroms kamen aus PV oder Akku, nicht 8 % des Stroms fürs Heizen. (danke an alteMade, simon42-Forum)

## 0.25.0 – 2026-12-17

### Neu

- **Stromkosten heute und gestern in der Karte:** Hast du die beiden Sensoren beim Wärmewacht-Gerät eingeschaltet, zeigt die Karte sie unter „Kosten“ neben „Strom Monat“, mit Netz- und PV-Anteil. Ausgeschaltet bleibt die Karte wie bisher. (danke an MelleD, simon42-Forum)

## 0.24.3 – 2026-12-17

### Behoben

- **Abtauungen am Ende eines Laufs werden im Rückblick richtig verrechnet:** Manche Wärmezähler (etwa EMS-ESP) ziehen die Wärme einer Abtauung wieder ab. Endet ein Lauf mit einer Abtauung, ist die Stunde insgesamt leicht negativ. Wärmewacht hielt das beim Lesen der Statistik (Rückblick, Kennlinie, Nachtragen) für einen neu gestarteten Zähler und ließ die Stunde samt Strom weg; die Arbeitszahl lag dadurch etwas zu hoch. Jetzt wird so ein kleiner Rücksprung (bis 1 kWh) mit den folgenden Stunden verrechnet wie beim laufenden Zählen. Der Bericht für Fehlermeldungen zählt verworfene Stunden jetzt je Stunde statt je Lesung der Statistik.

## 0.24.2 – 2026-12-16

### Behoben

- **HeishaMon ohne Kühlbetrieb ließ sich nicht einrichten:** Die Vorlage trägt die Kühl-Summen ein, und solange die Wärmepumpe nie gekühlt hat, haben sie noch keine Einheit. Die Einrichtung meldete deshalb „kein Energiezähler“. Ein Zähler, der noch nie einen Wert hatte, hält die Einrichtung jetzt nicht mehr auf und erzeugt keinen Reparaturhinweis; er zählt, sobald er den ersten Wert meldet. (danke an @zeror)

### Geändert

- **Einrichtung: Die Meldung zur Einheit nennt den Zähler:** Statt „Ein Energiezähler hat nicht die Einheit Wh, kWh oder MWh“ steht jetzt da, welcher Zähler gemeint ist und welche Einheit er meldet, etwa „Aquarea DHW Power Consumed (sensor.…) … (Einheit: W)“. Bisher musste man alle Felder durchsuchen. (danke an @hgehrts und @zeror)

## 0.24.1 – 2026-12-16

### Behoben

- **Ersparnis und Kosten der Saison springen nach einem Neustart nicht mehr kurz nach oben:** Die Grundpreise zählen ab der ersten Stunde mit Daten. Diese Stunde kannte Wärmewacht nach einem Neustart erst wieder nach ein paar Minuten, bis dahin zählten die Grundpreise ab Saisonbeginn. Fingen deine Daten erst nach dem Saisonbeginn an, etwa bei einer neuen Wärmepumpe, stand die Ersparnis kurz um den Gas-Grundpreis dieser Zeit zu hoch und fiel dann zurück. Jetzt merkt sich Wärmewacht die Stunde. Direkt nach dem Einrichten bleiben die Kosten die ersten Minuten unbekannt, bis sie feststeht. (danke an @obert99)

## 0.24.0 – 2026-12-16

### Bitte prüfen

- **EMS-ESP (Bosch, Buderus): Steht unter „Durchfluss“ der Sensor PC1 (Heizkreis)? Dann auf PC0 umstellen.** Unter *Neu konfigurieren* `sensor.boiler_pc0flow` eintragen: Wärmewacht misst die Spreizung an der Wärmepumpe, der Durchfluss muss dazu passen. Wer das Feld leer gelassen hat, weil PC0 beim Einrichten nicht verfügbar war, trägt es dort ebenso ein. Mehr unter „Behoben“.

### Neu

- **Stromkosten heute und gestern:** zwei neue Sensoren wie „Stromkosten Monat“, mit denselben Attributen zum Strom aus dem Netz und aus PV oder Akku. Beide sind ab Werk deaktiviert; aktivieren kannst du sie beim Wärmewacht-Gerät. Deaktiviert rechnen und schreiben sie nichts. „Heute“ steigt wie der Monat in Schritten von 10 Cent, „gestern“ ändert sich einmal am Tag und ist auf den Cent genau. Den eigenen Anteil kennt Wärmewacht erst, wenn Home Assistant die Stunde in der Statistik geschrieben hat; bis dahin zählt die laufende Stunde als Netzstrom. (danke an MelleD, simon42-Forum)
- **Vergleich mit dem alten Öl- oder Gaskessel:** In den Einstellungen unter „Weitere Preise und Vergleich mit dem alten Kessel“ gibt es jetzt einen Ölpreis (€ je 100 l) als Alternative zum Gaspreis und die Art des alten Kessels (Brennwert-, Niedertemperatur- oder Konstanttemperaturkessel, oder ein eigener Nutzungsgrad, wenn du ihn kennst). So zeigt die Ersparnis, was du gegenüber deinem alten Kessel tatsächlich sparst. Der Sensor heißt jetzt „Ersparnis ggü. altem Kessel Saison“, die Entity-ID bleibt; ohne neue Angaben rechnet er wie bisher mit Gas und Brennwertkessel. (danke an greteOne, simon42-Forum)
- **Heizkurve prüfen: Ventilöffnung von Versatile Thermostat:** Regelt Versatile Thermostat das Ventil selbst (etwa bei Sonoff TRVZB), liest Wärmewacht die Öffnung jetzt direkt am Thermostat, ohne Eintrag unter „Ventilöffnungen“. Ohne Ventil-Regelung zählt wie bisher der Heizanteil. (danke an hamanni, simon42-Forum)

### Behoben

- **Falscher Hinweis „Durchfluss unplausibel“ nach dem Neuladen:** Beim Start oder nach *Neu konfigurieren* liest Wärmewacht die Zähler mit dem Zeitpunkt ihrer letzten Änderung ein. Lief die Wärmepumpe dabei im Heizbetrieb, zählte die ganze Zeit seit dem letzten Neustart von Home Assistant noch einmal als Heizzeit, im gemeldeten Fall 188 Stunden an einem Tag. Dadurch fiel die Heizleistung viel zu klein aus und mit ihr der erwartete Durchfluss. Verzerrt waren an solchen Tagen auch die Tagesmittel von Spreizung und Vorlauf. Jetzt zählt nur die Zeit ab dem Start. (danke an eazy, simon42-Forum)
- **EMS-ESP: Durchfluss PC0 wird auch ohne aktuellen Wert gefunden:** Bosch- und Buderus-Wärmepumpen melden den Durchfluss erst ab etwa 900 l/h, darunter ist er in EMS-ESP 3.9 „nicht verfügbar“. War das gerade beim Einrichten so, blieb das Feld „Durchfluss“ leer. Jetzt trägt die Einrichtung PC0 trotzdem ein. Wer bisher PC1 (Heizkreis) eingetragen hat, stellt unter *Neu konfigurieren* auf `sensor.boiler_pc0flow` um, denn die Spreizung misst Wärmewacht an der Wärmepumpe. (danke an eazy und LoQue, simon42-Forum)
- **Schutzmeldungen bei laufendem Verdichter kein Befund mehr:** Meldet die Betriebsart etwa „Durchflussüberwachung“, während der Verdichter einfach weiterläuft, zählt das nicht mehr für „Auffällige Statusmeldungen“; eine Schutzfunktion, die wirklich greift, stoppt ihn. Störungen, Fehler und Alarme zählen weiter immer. (danke an MelleD, simon42-Forum)
- **Viel weniger Schreibzugriffe auf die Datenbank:** Arbeitszahlen, Kosten und Ersparnis schrieben bei laufender Wärmepumpe fast jede Minute eine Zeile in den Recorder, weil sich ihre Attribute (`heat_kwh`, `electricity_kwh`, `kwh_own`, `kwh_from_grid` usw.) mit jedem Zählerwert ändern, auch wenn der angezeigte Wert gleich bleibt. Gemessen waren das rund 14.000 Zeilen am Tag. Ändern sich nur diese Attribute, schreibt Wärmewacht sie jetzt höchstens alle 15 Minuten; ein neuer Wert wird weiter sofort geschrieben. Das schont vor allem SD-Karten. Die Attribute und die Zeile „eigener Strom“ in der Karte sind dadurch bis zu 15 Minuten alt.
- **Abtauen löst kein „Auffälliges Takten“ mehr aus:** Manche Wärmepumpen (etwa Daikin Altherma 3) stoppen den Verdichter beim Wechsel ins Abtauen und zurück. Jede Abtauung ergab so einen Kurzlauf, und der Befund schlug an. Ein Lauf, der überwiegend abtaut, und ein Neustart bis 3 Minuten danach zählen jetzt nicht mehr als Kurzlauf, nicht für die kürzeste Pause und nicht für den Befund; Starts zählen weiter. Wie viele Starts das Abtauen ausgelöst hat, zeigen die neuen Attribute `defrost_starts` an „Starts heute“ und `defrost_starts_24h` am Befund. Bei Panasonic (HeishaMon) ist es genauso: Der Verdichter geht am Anfang und am Ende des Abtauens auf 0 Hz. (danke an octek0815, simon42-Forum, sowie @Head und @kretzp)

### Geändert

- **Luxtronik (alpha innotec, Novelan) nicht mehr Beta.** An einer echten Anlage geprüft: Die Vorlage findet alle Zähler, auch Strom je Betriebsart, mit den richtigen Einheiten und Zustandsklassen. In der Einrichtung steht sie deshalb jetzt ohne „(beta)“. (danke an Tialk, simon42-Forum)
- **Heizkurve prüfen: realistischere Ventil-Schwellen für motorische Stellantriebe:** Bei motorischen Stellantrieben am Verteiler oder an voreingestellten Heizkörperventilen kommt ab etwa 50 % Öffnung kaum noch mehr Durchfluss nach, und Proportionalregler fahren bei einer kleinen Untertemperatur im Tagesmittel selten an 90 % heran, während wöchentliche Entkalkungsfahrten den beobachteten Höchstwert auf 100 % setzen. „Höher als nötig“ verlangt beim weitesten Ventil deshalb jetzt höchstens 35 % statt 50 % im Tagesmittel, und „zu tief“ greift bei echten Ventilöffnungen schon ab 60 % (beim reinen Heizanteil ohne Ventil bleibt es bei 90 %). Die Karte „Gesundheit“ nennt bei „zu tief“ jetzt den betroffenen Raum (neues Attribut `cold_room` je Band) und rät, den Durchfluss zum Raum (hydraulischer Abgleich) oder die Kurve zu prüfen.
- **Heizkurve prüfen: „Heizanteil“ statt „Ventil“:** Meldet ein Thermostat keine Ventilöffnung, nimmt Wärmewacht den Anteil der Zeit, in der es heizt. Die Karte schreibt dann „höchster Heizanteil“ statt „weitestes Ventil“; neues Attribut `lead_share` je Band. (danke an ottokar, simon42-Forum)
- **Hinweis am Feld „Durchfluss“:** gemeint ist der Durchfluss durch die Wärmepumpe, dort, wo Vor- und Rücklauf gemessen werden, nicht der eines Heizkreises; bei Bosch/Buderus über EMS-ESP also PC0, nicht PC1. Bisher stand dort „Durchfluss im Heizkreis“. (danke an LoQue, simon42-Forum)
- **Hinweis am Feld „Vorlauftemperatur“:** gemeint ist der Vorlauf am Austritt der Wärmepumpe, vor Pufferspeicher oder Mischer, nicht der eines Heizkreises. (danke an the_MiCrO, simon42-Forum)
- **Tooltips in den Karten:** Fährst du mit der Maus über eine Kachel oder einen Kopf der Arbeitszahl-Tabelle, erklärt ein kurzer Satz, was sie zeigt (auf Handy und Tablet nicht, dort reichen die Titel).
- **Karten klarer beschriftet:** „Kurzläufe heute“, „Laufzeit je Start heute“, „Kürzeste Pause heute“, „Ersparnis Kessel Saison“ und „Wärme je kWh Saison“ (jetzt in ct/kWh) sagen, welchen Zeitraum sie zeigen. Die Laufzeit je Start der letzten 7 Tage steht als Zeile unter der von heute statt in einer eigenen Kachel. Unter „Spreizung 7 Tage“ steht, dass es der Heizbetrieb an kalten Tagen ist, unter „Abtauungen heute“, dass die Zusatzzeile die letzten 7 Tage meint.
- **Diagramme Laufzeit und Heizleistung:** Zeigen sie beide Saisons, nennt die Legende sie, nicht der Titel; die laufende Saison ist in beiden Diagrammen die helle Farbe. Die größte Leistung ist ein grüner Ring mit ihrem Wert, nicht mehr leicht mit der kleinsten Leistung zu verwechseln.
- **Kühlen-Zeile nur mit Werten:** Die Tabelle der Arbeitszahlen zeigt die Zeile „Kühlen“ erst, wenn sie einen Wert hat. Viele Wärmepumpen liefern Zähler fürs Kühlen, auch wenn Kühlen aus ist; bisher stand dann eine Zeile nur mit „–“ da. Sobald gekühlt wird, erscheint sie von selbst. (danke an ottokar, simon42-Forum)
- **Kleinigkeit:** Auf 0 gerundete Werte stehen als „0“, nicht als „-0“ (z. B. „erwartet unter 0 °C“).
- **README:** Fragen, Ideen und Erfahrungen gern in den neuen GitHub-Discussions; Fehler weiter als Issue.

## 0.23.3 – 2026-11-18

### Behoben

- **„Zähler steht still“ bei Zählern, die nur alle paar Stunden steigen:** Luxtronik schreibt den Strom „Eingesetzte Energie Heizung“ nur alle 2 Stunden, Wärmewacht meldete ihn deshalb nach einer Stunde Laufzeit als stillstehend. Jetzt merkt sich Wärmewacht den üblichen Abstand jedes Zählers und meldet erst beim Dreifachen, höchstens nach 6 Stunden. (danke an @mroesch99)

## 0.23.2 – 2026-11-17

### Behoben

- **Heizleistung je Außentemperatur: Bedarf aus Tagesmitteln.** Mit Nachtabsenkung, Zeitprogramm oder Sperrzeit fiel der Bedarf in der Karte „Takte“ mit der Kälte, weil die kalten Nachtstunden kaum Wärme bekommen. Jetzt zählt je Tag die Heizwärme, eingeordnet nach dem Tagesmittel draußen; eine Klasse braucht dafür 3 Tage. Neues Attribut `demand_days` in `classes`. (danke an sjheinz, simon42-Forum)

## 0.23.1 – 2026-11-17

### Behoben

- **„Auswertung ab“ lässt sich wieder entfernen:** Das Datumsfeld von Home Assistant kann man nicht leeren. Ist ein Datum gespeichert, gibt es darunter jetzt den Haken „Datum entfernen, wieder alles auswerten“.

## 0.23.0 – 2026-11-17

### Neu

- **Auswertung neu beginnen:** Im Zahnrad gibt es den eingeklappten Abschnitt „Auswertung neu beginnen“ mit dem Feld „Auswertung ab“. Etwa nach dem Einbau einer neuen Wärmepumpe oder dem Tausch eines Bauteils lässt Wärmewacht die Tage davor bei AZ-Kennlinie, Heizkurve, Heizlast, Gütegrad und Befunden weg. Zähler, Arbeitszahlen und Kosten bleiben, wie sie sind. (danke an @obert99)
- **Gemessene Heizkurve ohne Ausreißer:** Tage weit neben der Geraden, etwa die ersten Wochen einer neuen Anlage, zählen nicht mehr mit und erscheinen in der Karte blass. Neue Attribute `outliers` und `outlier_points`. (danke an @obert99)

### Geändert

- **Formular prüft die Hauszähler:** Hat Netzbezug-, Einspeise-, PV- oder Batteriezähler keine Langzeitstatistik mit Summe, meldet das Formular das, statt still jede Stunde als Netzstrom zu rechnen. Der häufigste Fall: zwei PV-Anlagen mit dem Helfer „Kombinieren der Zustände mehrerer Sensoren“ zusammengefasst; eine Sensor-Gruppe mit eingestellter Zustandsklasse geht. Der „Bericht für Fehlermeldung“ nennt dazu Einheit und Zustandsklasse jedes Hauszählers und die Stunden des Monats ohne ihre Statistik. (danke an eazy und octek0815, simon42-Forum)

## 0.22.0 – 2026-11-17

### Neu

- **Bosch HomeCom: lokaler Ersatz für den Kompressorstatus.** Fällt die Cloud aus, etwa nach einer verlorenen SingleKey-Anmeldung, nimmt Wärmewacht den lokalen Sensor „Kältekreis“ (`bosch_homecom` ab 1.6.3 mit lokalem Zugang). Abtauungen und die Betriebsart der Läufe gehen dann nicht mehr verloren. Ohne neues Feld: Wärmewacht findet den Sensor selbst und ergänzt bestehende Einträge beim nächsten Start.

### Geändert

- **Karte „Kosten“: eigener Strom und Netzstrom in kWh.** Mit Netzbezug-Zähler zeigen „Strom Monat“ und „Strom Saison“ jetzt auch, wie viele kWh aus PV oder Batterie und wie viele aus dem Netz kamen, etwa „eigen 102 kWh (Heizen 31 %, WW 58 %) · Netz 287 kWh“. Bisher standen dort nur die Anteile. (danke an Joachim-xo, simon42-Forum)
- **Hilfetext „Strom Kompressor gesamt“:** Zählt dieser Zähler auch den Heizstab mit, die Heizstab-Felder leer lassen (sonst zählt der Heizstab doppelt).

## 0.21.0 – 2026-11-16

### Geändert

- **Ziel ausnehmen wird beachtet.** Nimmst du bei Räumen oder Ventilöffnungen einen Bereich, ein Gerät oder eine Entität über „Ziel ausnehmen“ aus (Home Assistant 2026.11), zählt Wärmewacht sie nicht mit, etwa einen Raum mit Thermostat, aber ohne Heizung. (danke an the_MiCrO, simon42-Forum)
- **Heizkurve prüfen: fester Ventilwert zählt nicht.** Bewegt sich ein Ventilwert an mindestens 3 Heiztagen gar nicht, etwa eine als Sensor eingetragene Voreinstellung, zählt der Raum, als hätte er kein Ventil. Die Karte und das Attribut `constant_valves` nennen ihn. So blockiert ein fester Wert das Urteil „höher als nötig“ nicht mehr.
- **Räume über Bereich oder Etage: Heizungsgruppe statt Wandthermostat.** Liegt im Raum eine Heizungsgruppe, zählt nur sie; ihre Wandthermostate kamen bisher ein zweites Mal dazu. Einzeln gewählte Thermostate zählen weiter.
- **Homematic IP Local mit FALMOT im README.** Bleibt dort der „Ventil-Öffnungsgrad“ unbekannt (etwa bei HmIP-Wired), steht jetzt beschrieben, wie du über den Parameter LEVEL an die Ventilwerte kommst. (danke an the_MiCrO, simon42-Forum)

## 0.20.2 – 2026-11-16

### Behoben

- **Homematic IP Local: FALMOT-Kanäle als „Level“.** Zeigt Homematic IP Local die Ventilöffnung eines Fußbodenheizungs-Controllers als Zahl „Level ch1“ in %, nimmt Wärmewacht sie jetzt mit, wenn du den Controller als Gerät oder über ein Label wählst. Über einen Bereich zählt so ein „Level“ nur bei Heizungsstellantrieben, nicht bei Rollläden. (danke an the_MiCrO, simon42-Forum)

## 0.20.1 – 2026-11-16

### Behoben

- **Homematic IP Local: Ventil-Kanäle eines Geräts werden erkannt.** Wählst du bei den Ventilöffnungen einen Fußbodenheizungs-Controller (FALMOT) oder ein Heizkörperthermostat als Gerät, findet Wärmewacht jetzt auch dessen „Ventil-Öffnungsgrad“, selbst wenn du die Entitäten umbenannt hast. (danke an the_MiCrO, simon42-Forum)

## 0.20.0 – 2026-11-16

### Neu

- **Heizkurve prüfen: Geräte, Labels und Bereiche statt jeder Entität einzeln.** Bei den Ventilöffnungen kannst du jetzt ein Gerät (etwa den Fußbodenheizungs-Controller) oder ein Label wählen, Wärmewacht nimmt dann alle Ventil-Kanäle darin, auch später hinzukommende. Bei den Räumen gehen ganze Bereiche oder Etagen, dann zählen alle Thermostate darin. Bestehende Einstellungen bleiben, wie sie sind. (danke an the_MiCrO, simon42-Forum)
- **Takte: laufende Saison neben der Vorsaison.** Die Diagramme „Laufzeit Heizen“ und „Heizleistung je Außentemperatur“ zeigen neben der Vorsaison jetzt auch die laufende Saison als zweite Linie, soweit ihre Temperaturklassen genug Stunden haben. So siehst du, ob sich am Takten oder an der kleinsten Leistung etwas geändert hat.

### Geändert

- **Heizkurve (gemessen): unsichere Gerade gekennzeichnet.** Hängt der Vorlauf kaum von der Außentemperatur ab (R² unter 0,3), heißt die Gerade in der Legende „Gerade (unsicher, R² …)“. Das kommt etwa bei einer sehr flachen Heizkurve vor, deren milde Tage an der kleinsten Leistung über dem Soll laufen.

## 0.19.0 – 2026-11-16

### Neu

- **Heizkurve prüfen: Sollwerte als eigene Entitäten.** Meldet dein Thermostat das Soll als eigenen Sensor oder als Zahl, trägst du ihn unter „Sollwerte (optional)“ ein. Er zählt für den Raum seines Bereichs, auch mit Nachtabsenkung, wo eine feste Wunschtemperatur den Raum nachts zu kalt aussehen ließe. (danke an MartyBr, simon42-Forum)
- **Diagramm der gemessenen Heizkurve.** Die Karte „Kennlinie und Heizlast“ zeigt den Vorlauf jedes Heiztags über der Außentemperatur, dazu die Gerade, die auch „Vorlauf bei 0 °C“ ergibt. Mit dem Heizkurven-Check sind die Tage nach dessen Urteil je Temperaturbereich eingefärbt: Kurve könnte tiefer, passt oder zu tief. (danke an suedschwede, simon42-Forum)

### Behoben

- **Diagramme der Karten: letzte Beschriftung der Temperaturachse vollständig.** Rechts am Rand war sie bisher abgeschnitten (etwa „15 °“ statt „15 °C“).

### Geändert

- **Einheit der PV- und Batteriezähler im Formular.** Der Abschnitt „Eigene PV und Batterie in den Kosten“ sagt jetzt, dass Energiezähler in kWh (auch Wh, MWh) gemeint sind, fortlaufend oder täglich zurückgesetzt, keine Leistung. (danke an alteMade, simon42-Forum)

## 0.18.0 – 2026-11-16

### Neu

- **Heizkurve prüfen: Heizanteil für Thermostate ohne Ventilstellung.** Meldet ein Thermostat nur, ob es gerade heizt (etwa TP-Link Kasa KE100), nimmt Wärmewacht den Anteil der Zeit, in der es heizt, statt der Ventilöffnung. Der Prüfschritt und die Übersicht im Zahnrad zeigen dann „Heizanteil“. (danke an ottokar, simon42-Forum)
- **Demo mit Heizkurven-Check.** Die [Demo](https://waermewacht.github.io/integration/) zeigt jetzt auch „Heizkurve höher als nötig“ mit vier erfundenen Räumen: Im milden Herbst halten alle ihr Soll, obwohl kein Ventil auch nur halb offen steht, in der kalten Januarwoche passt die Kurve. Ein Klick auf die Zeile zeigt die Bänder und Räume.

### Geändert

- **„Heizkurve höher als nötig“ auch bei offenen Ventilen,** wenn alle Räume ein paar Heiztage lang mindestens 0,5 K zu warm sind. Bisher galt das nur ohne Ventilangaben; ein Leitraum, dessen Thermostat sein Ventil absichtlich offen hält, kam so nie zu diesem Urteil.

## 0.17.0 – 2026-11-16

### Neu

- **Neu konfigurieren findet die Wärmepumpe wieder.** Legt die Quelle neue Entitäten an und die alten verschwinden, etwa nach dem Umstellen von EMS-ESP auf das Namensformat „Mehrfachinstanzen“, sucht *Neu konfigurieren* bei einem Eintrag mit Vorlage die Wärmepumpe neu und trägt die neuen Entitäten ein. Das Formular nennt, was ersetzt wurde. Was Wärmewacht bisher gezählt hat, bleibt, und die alten Zähler dienen weiter dem Rückblick. (danke an @cheyrich)

## 0.16.0 – 2026-11-16

### Neu

- **Heizkurve prüfen: Prüfschritt nach dem Speichern.** Änderst du die Räume, zeigt Wärmewacht nach OK je Raum Temperatur, Soll und Ventil mit den Werten von gerade eben und woher sie kommen, dazu Entitäten ohne Bereich und Ventile, deren Bereich zu keinem Raum gehört. Mit „Passt, speichern“ wird gespeichert, mit „Ändern“ geht es zurück ins Formular.
- **Mehr Quellen für die Ventilöffnung:** Netatmo-Ventile (`heating_power_request`) und Uponor (`pulse_width_modulation`) liest Wärmewacht am Thermostat von selbst, Ventile von Bosch Smart Home und die Zahl „Valve control“ von Z-Wave-Thermostaten (0–99) lassen sich unter „Ventilöffnungen“ wählen. Hat ein Raum kein Ventil, nennt der Prüfschritt passende Entitäten aus seinem Bereich, auch deaktivierte.

### Geändert

- **Mehrere Ventile in einem Raum: das am weitesten offene zählt**, nicht mehr der Mittelwert. So rechnet auch eine Homematic-IP-Heizgruppe ihre Ventilöffnung.
- **Hinweise zum Melden.** Die Einrichtung, der Abschnitt „Weitere Felder“ und der Prüfschritt der Heizkurve sagen jetzt, wohin man sich wenden kann, wenn die eigene Wärmepumpe, ein Zähler, ein Thermostat oder ein Ventil nicht erkannt wird: Daraus wird eine Vorlage bzw. eine neue Quelle.
- **Klarere Hilfetexte zu Räumen und Ventilen.** Die Ventilöffnung melden bei Homematic IP über die HCU-Integration die Heizgruppen (das am weitesten offene Ventil des Raums), nicht die Wandthermostate; mit der Homematic-IP-Integration von Home Assistant kommen die Sensoren „Ventilstellung“ ins Feld „Ventilöffnungen“; Ventil-Sensoren eines Controllers in einem anderen Raum brauchen den Bereich ihres Raums.

## 0.15.0 – 2026-11-16

### Neu

- **Heizkurve prüfen.** Im neuen eingeklappten Abschnitt „Heizkurve prüfen (optional)“ wählst du deine Raumthermostate oder Raumthermometer, die Räume nimmt Wärmewacht aus den Bereichen von Home Assistant. Der neue Befund „Heizkurve höher als nötig“ meldet, wenn alle Räume ihr Soll halten und selbst das am weitesten offene Ventil höchstens halb offen steht, getrennt nach Außentemperatur. Die Ventilöffnung von Homematic-IP-Thermostaten liest Wärmewacht von selbst, andere Ventile kannst du als Sensor in % dazunehmen. Mit eigenem Text in der Karte „Gesundheit“ und im Blueprint „Befund melden“. ([mehr](README.md#heizkurve-höher-als-nötig)) (danke an suedschwede, MartyBr, octek0815, Joachim-xo, the_MiCrO und alteMade, simon42-Forum)

## 0.14.1 – 2026-11-15

### Geändert

- **Karte „Jetzt“ zeigt, wenn der Kompressor läuft.** Das Symbol der Überschrift und die Werte von „Betriebsart“ und „Kompressor“ erscheinen dann in der Akzentfarbe deines Designs. (danke an MelleD, simon42-Forum)

## 0.14.0 – 2026-11-15

### Bitte prüfen

- **„Starts heute“, „Kurzläufe heute“ und „Abtauungen heute“ zählen jetzt als Tageszähler.** Sie beginnen um Mitternacht neu und haben die Zustandsklasse `total`. Damit zeigt das Statistik-Diagramm mit Zeitraum „Tag“ und Statistiktyp „Änderung“ die Anzahl je Tag; „Max“ nahm bisher den Endstand vom Vortag mit. Home Assistant stellt die Statistik dieser drei Sensoren nach dem Update von selbst um, ab dann gibt es für sie kein Minimum, Maximum und Mittel mehr. Wer sie in einem Statistik-Diagramm zeigt: auf „Änderung“ umstellen. (danke an alteMade, simon42-Forum)

## 0.13.1 – 2026-11-14

### Geändert

- **Bosch/Buderus Home Comfort: Durchfluss aus dem Primärkreis.** Die Vorlage nimmt jetzt zuerst den Durchfluss an der Wärmepumpe (PC0), weil Wärmewacht ihn mit der Spreizung an der Wärmepumpe vergleicht; der Heizkreis 1 (PC1) bleibt Rückfall. Meldet PC0 „unter dem Messbereich“, überspringt Wärmewacht den Wert. Bestehende Einträge behalten ihre Zuordnung; wer umstellen will, wählt unter *Neu konfigurieren* „Volumenstrom primär“. (danke an @SoftwareSchmied)

## 0.13.0 – 2026-11-14

### Neu

- **Bosch/Buderus Home Comfort: Kühlen, eingestellte Betriebsart und Durchfluss.** Die Vorlage trägt mit dem lokalen Zugang „Kühlen läuft“ und den Durchfluss im Heizkreis 1 (PC1) ein, dazu die eingestellte Betriebsart von Heizkreis 1. Bestehende Einträge: unter *Neu konfigurieren* von Hand nachtragen. (danke an @SoftwareSchmied)

### Geändert

- **Merker (an/aus) dürfen auch Sensoren sein.** „Abtauen läuft“, „Warmwasser läuft“, „Kühlen läuft“ und „Heizen läuft“ bieten jetzt auch Sensoren mit den Zuständen `on`/`off` (Geräteklasse `enum`) an, etwa die lokalen Signale von Bosch/Buderus Home Comfort. (danke an @SoftwareSchmied)
- **Sole/Wasser-Wärmepumpen ohne „Abtauungen heute“.** Ist die Quelltemperatur (Sole) eingetragen, legt Wärmewacht den Sensor nicht mehr an und räumt einen schon vorhandenen weg; die Karte „Takte“ zeigt die Kachel dann nicht. Sole- und Wasser-Wärmepumpen tauen nicht ab. (danke an MartyBr, simon42-Forum)
- **Karte „Takte“: Die Diagramme nennen die Saison.** „Laufzeit Heizen je Außentemperatur“ und „Heizleistung je Außentemperatur“ zeigen im Titel, ob die Werte aus der Vorsaison oder der laufenden Saison kommen – im Herbst ist es meist noch die Vorsaison, wie bei „Läuft durch unter“.
- **Übersicht im Zahnrad nennt einen verstellten Saisonbeginn.** Beginnt die Saison nicht am 1. Juli, steht unter „Grenzen“ z. B. „Saison ab Oktober“: Alle Saisonwerte hängen daran, und das Feld steht im eingeklappten Abschnitt „Grenzen und Auswertung“.

## 0.12.0 – 2026-11-14

### Neu

- **Gemessene Heizleistung je Außentemperatur.** Aus den Stunden, in denen die Wärmepumpe durchgehend heizt, zeigt „Läuft durch unter“ je 2-K-Klasse die kleinste und größte gemessene Leistung und den Wärmebedarf des Hauses; die Karte „Takte“ zeigt beides in einem zweiten Diagramm. Wo der Bedarf unter die kleinste Leistung fällt, muss sie takten. Kein neues Feld nötig, die Datenblattwerte unter „Leistung je Heizlast“ bleiben zur Gegenprobe.

### Behoben

- **Englische README: Beispiel-Vorlage „Effizienz gesunken“ zeigte seit 0.7.0 keinen Vergleichswert.** Sie las noch das alte Attribut `ratio_previous_same_weather`; jetzt `ratio_expected` wie in der deutschen README. Wer die englische Vorlage kopiert hat, tauscht die eine Zeile aus.

## 0.11.0 – 2026-11-14

### Neu

- **Sole/Wasser- und Wasser/Wasser-Wärmepumpen: Gütegrad mit der Quelltemperatur.** Unter Neu konfigurieren → Messwerte → Quelltemperatur (Sole) (bei einem Eintrag mit Vorlage unter „Weitere Felder“) trägst du die Temperatur der Quelle am Eintritt in die Wärmepumpe ein (etwa den Sole- oder Primärkreis-Vorlauf). Gütegrad, „Heizkurve 2 K tiefer“ und „Warmwasser 2 K kälter“ rechnen dann damit statt mit der Außentemperatur, die im Winter einen zu hohen Gütegrad ergab; die Karte vergleicht dann mit dem Fraunhofer-Feldtest für Sole/Wasser (0,44–0,52). Bei Luft/Wasser bleibt das Feld leer. (danke an MartyBr, simon42-Forum)

## 0.10.0 – 2026-11-14

### Neu

- **Neuer Befund „Anlagendruck gesunken“.** Sinkt der Druck des Heizungswassers in einer Woche um mindestens 0,3 bar unter den höchsten Wochenwert der drei Monate davor, meldet Wärmewacht das, etwa wegen einer Undichtigkeit oder eines Ausdehnungsgefäßes, das Luft verliert. Mit EMS-ESP schlägt er auch an, sobald der Druck unter 1,05 bar liegt. Nach dem Nachfüllen ist der Befund wieder aus; Entlüften allein löst ihn normalerweise nicht aus. Die Benachrichtigung des Blueprints „Befund melden“ sagt, was zu tun ist. Die EMS-ESP-Vorlage nimmt den Anlagendruck (`syspress`) von selbst, sonst unter Neu konfigurieren → Messwerte → Anlagendruck (bei einem Eintrag mit Vorlage unter „Weitere Felder“) eintragen. (danke an die Antworten auf die Umfrage, simon42-Forum)
- **Neue Vorlage (beta): Bosch/Buderus Home Comfort** ([`bosch_buderus_heating`](https://github.com/SoftwareSchmied/ha-bosch-buderus-heating), Bosch-Cloud und lokal über K40/K40RF): Arbeitszahlen je Betriebsart aus Lebenszeit-Zählern, Takte, Abtauungen und Anlagendruck. Wärmewacht findet die Wärmepumpe beim Einrichten von selbst. (danke an @SoftwareSchmied)

## 0.9.0 – 2026-11-13

### Neu

- **Viessmann ViCare: Wärme und Arbeitszahl (experimentell).** Sobald Home Assistant für ViCare die Wärme je Betriebsart liefert (home-assistant/core#192458), erkennt die Vorlage „Heating heat production today“ und „DHW heat production today“ von selbst und rechnet die Arbeitszahl. Bis dahin ändert sich nichts. Aus dem Quellcode abgeleitet, noch an keiner echten Anlage bestätigt; nicht jedes Gerät meldet die Wärme. (danke an JosefinBerlin, simon42-Forum)

### Behoben

- **Kein Verbrauch mehr aus kurzen Aussetzern eines Zählers.** Fällt ein Zähler kurz ab (etwa eine Vorlage, die zwei Shelly-Phasen addiert und bei einer Neuverbindung erst auf 0 oder eine Phase fällt) und springt binnen Sekunden auf den alten Wert zurück, bucht Wärmewacht nichts. Bisher konnte beim zweiten Aussetzer der Wert einer Phase als Verbrauch gebucht werden (beobachtet: 40 kWh Heizstab auf einmal). Schon gebuchte Werte ändert das Update nicht. (danke an @Thomas-Dipling)

### Geändert

- **Karte Arbeitszahlen: Spalte „Heute“ nur, wenn eingeschaltet.** Die Sensoren „AZ … heute“ sind standardmäßig deaktiviert; die Spalte zeigte bis dahin nur „–“. Jetzt erscheint sie, sobald einer davon aktiviert ist. (danke an Joachim-xo, simon42-Forum)

## 0.8.0 – 2026-11-13

### Bitte prüfen

- **Die Attribute der Hochrechnung hängen jetzt an „Starts pro Jahr“, nicht mehr an „Starts heute“.** `starts_per_year_projected` ist der Wert des neuen Sensors, `starts_field_class` heißt dort `field_class`; `starts_per_day_7d`, `starts_7d_days`, `starts_7d_observed_hours` und `starts_7d_reason` heißen gleich. Wer sie in eigenen Karten oder Automationen nutzt, stellt dort auf den neuen Sensor um. Die Karte „Takte“ macht das selbst.

### Neu

- **Neuer Sensor „Starts pro Jahr“, gezählt statt grob hochgerechnet.** Reicht die Langzeitstatistik des Startzählers 12 Monate zurück, zeigt er die Starts der letzten 12 Monate; ohne Startzähler die selbst gezählten, sobald Wärmewacht ein Jahr mitzählt. Sonst rechnet er Heizen und Warmwasser getrennt hoch: Heizstarts je Heiztag der letzten Woche mal Heiztage im Jahr (aus der Außentemperatur der letzten 12 Monate und der Heizgrenze), dazu die übrigen Starts mal 365. Bisher stand hier die letzte Woche mal 365, im Winter also deutlich zu hoch. Die Kachel sagt, wie der Wert zustande kam, ein Klick öffnet seinen Verlauf. (danke an MelleD und alteMade, simon42-Forum)
- **Neuer Sensor „Warmwasser 2 K kälter“.** Er zeigt, wie viel Strom im Jahr ein um 2 K kälteres Warmwasser gespart hätte, mit festem Strompreis auch in Euro, als Kachel in der Karte „Warmwasser“. Gerechnet aus den Warmwasser-Ladungen der letzten 30 Tage; ob das Wasser dann noch warm genug ist, entscheidest du. (danke an die Antworten auf die Umfrage, simon42-Forum)
- **„Heizstab-Anteil Saison“ mit Vergleichswert.** Das Attribut `field_mean_percent` nennt den mittleren Heizstab-Anteil im Feldtest des Fraunhofer ISE (1,3 %).
- **Neuer Sensor „Heizkurve 2 K tiefer“** in kWh. Ein Klick auf die gleichnamige Kachel öffnete bisher den Gütegrad, weil der Wert nur dessen Attribut war; jetzt öffnet sie den eigenen Verlauf. (danke an alteMade, simon42-Forum)

### Geändert

- **Blueprint „Befund melden“ zweisprachig, mit weiteren Aktionen (z. B. Telegram) und dem Namen der Wärmepumpe im Titel, wenn du mehrere hast.** Das Handy wählst du jetzt direkt aus; unter „Weitere Aktionen“ (eingeklappt) gehen Telegram und andere Dienste mit `{{ title }}` und `{{ message }}`, dort steht auch das bisherige Feld „Zusätzlich senden an“. Bestehende Automationen laufen unverändert; die Neuerungen gibt es nach einem erneuten Import des Blueprints. Mehr im README unter [Benachrichtigen](README.md#benachrichtigen).
- **„Starts heute“, „Starts gestern“, „Kurzläufe heute“ und „Abtauungen heute“ als Zahlen im Verlauf.** Ohne `state_class` zeigte Home Assistant sie als bunte Zeitleiste mit Texten; jetzt als Linie, und sie lassen sich in Statistik-Diagrammen verwenden. (danke an alteMade, simon42-Forum)

## 0.7.4 – 2026-11-12

### Neu

- **Außentemperatur in der Karte „Wärme und Strom je Monat“.** Das Monatsmittel der Außentemperatur erscheint als Linie mit eigener Achse in °C, Minimum bis Maximum als blasses Band dahinter; die Werte stehen im Tooltip. Das braucht eine Langzeitstatistik des Außenfühlers (`state_class: measurement`), sonst bleibt die Karte wie bisher. (danke an suedschwede, simon42-Forum)

## 0.7.3 – 2026-11-12

### Geändert

- **Kosten trotz fehlender alter Preise.** Beginnen die Preise des Strompreis-Sensors erst im Lauf des Monats oder der Saison (Sensor neu, oder bisher ohne `state_class`), blieben „Stromkosten“, „Wärmekosten je kWh“ und die Ersparnis bis zum Ende des Zeitraums unbekannt. Jetzt rechnen sie ab dem ersten Tag mit Preisen, das Attribut `priced_from` nennt ihn. Fehlen Preise mitten im Zeitraum, bleiben die Kosten wie bisher unbekannt. (danke an @kamaradclimber)

## 0.7.2 – 2026-11-12

### Bitte prüfen

- **Zeigt „Strom Stillstand“ für die Zeit vor der Einrichtung viel mehr als „Stillstand-Leistung 7 Tage“ erwarten lässt? Dann einmal „Rückblick neu berechnen“ drücken.** Die Schaltfläche steht auf der Geräteseite der Wärmepumpe unter *Konfiguration*. Sie rechnet die Zeit vor der Einrichtung neu, ohne die Werte seit der Einrichtung zu ändern.

### Behoben

- **Zu viel Stillstand im Rückblick, wenn der Wärmezähler einmal gesprungen war.** Eine Stunde mit unplausiblem Wärmewert (Sprung, Rückfall danach) lässt Wärmewacht weg. Ihren Strom aber behielt es, und weil die Stunde dann keine Wärme hatte, zählte er als Stillstand. So wurden aus Laufstunden Stillstandsstunden: „Strom Stillstand“ war zu hoch, „AZ Heizen+WW“ zu niedrig, die AZ je Betriebsart stimmte. Jetzt fällt in einer solchen Stunde auch der Strom derselben Betriebsart weg. (danke an sjheinz, simon42-Forum)

## 0.7.1 – 2026-11-12

### Neu

- **Kosten sagen, warum sie unbekannt sind.** Fehlt für eine Stunde mit Strom der Preis, bleiben „Stromkosten Monat“, „Stromkosten Saison“ und „Wärmekosten je kWh Saison“ wie bisher unbekannt, haben jetzt aber das Attribut `reason: no_price`. Meist hat der Preissensor keine `state_class`, dann behält Home Assistant seine Preise nur etwa 10 Tage. Ein zusätzlich eingetragener fester Strompreis füllt die Lücken, siehe README. (danke an @kamaradclimber)
- **Bericht für Fehlermeldungen:** nennt jetzt je Zähler die zuletzt verworfenen Stunden (`hours left out`) und zum Preissensor Einheit, `state_class` und die Stunden ohne Preis je Monat und Saison.

### Geändert

- **HeishaMon (Panasonic Aquarea) nicht mehr Beta.** An einer echten Anlage geprüft: Alle Zuordnungen der Vorlage stimmen, Einheiten und Zustandsklassen auch. In der Einrichtung steht sie deshalb jetzt ohne „(beta)“. (danke an @kamaradclimber)

## 0.7.0 – 2026-11-11

### Bitte prüfen

- **Schaltfläche „Effizienzvergleich neu starten“ entfällt.** Wer sie in einer Automation oder auf einem Dashboard hat, nimmt sie dort heraus; Home Assistant entfernt die Entität beim Update. Ein laufender Neustart endet sofort, „Effizienz gesunken“ urteilt gleich wieder.
- **Neue Attribute an „Effizienz gesunken“.** `ratio_previous_same_weather` heißt jetzt `ratio_expected`, statt `classes` gibt es `by_outdoor`. Wer sie in eigenen Vorlagen nutzt (etwa die Markdown-Karte aus dem README), passt sie an. Der Grund `comparison_restarted` entfällt, neu ist `outside_previous_range`.

### Geändert

- **„Effizienz gesunken“ rechnet Wetter und Vorlauf heraus.** Bisher verglich Wärmewacht die AZ Heizen je Außentemperatur mit der Vorsaison. Eine geänderte Heizkurve verfälschte das: Eine gesenkte versteckte einen echten Verlust, eine gehobene sah wie einer aus. Deshalb gab es die Schaltfläche, die den Vergleich für 28 Tage neu startete, und die wurde leicht gedrückt, ohne dass sich etwas geändert hatte. Jetzt lernt Wärmewacht aus der Vorsaison, wie viel Strom die Anlage je kWh Wärme bei welchem Hub braucht (Vor- und Rücklauf minus Außentemperatur), und vergleicht die laufende Saison mit dieser Erwartung. An einer echten Anlage streute der Vergleich über zwei Saisons nur noch um etwa 2 % statt 5 %, auch über eine gesenkte Heizkurve hinweg. Kennt die Vorsaison den Vorlauf oder das Wetter der laufenden Saison nicht, heißt es „Vorlauf oder Wetter anders als Vorsaison“, statt zu raten. Ohne Vorlauf mit Langzeitstatistik rechnet das Modell mit der Außentemperatur, so wie bisher. Die Karte zeigt „AZ Heizen 4,2, erwartet 4,3“. Herleitung in `docs/GESUNDHEITSCHECK.md` 4.1a. (danke an ottokar und octek0815, simon42-Forum)

## 0.6.7 – 2026-11-11

### Bitte prüfen

- **Ein Stromzähler für alle Betriebsarten (oder ein gemeinsamer Wärmezähler): einmal „Rückblick neu berechnen“ drücken.** Das gilt, wenn die Wärmezähler eine kürzere Langzeitstatistik haben als der Stromzähler. Dann waren AZ Heizen+WW Monat, Saison und gesamt viel zu niedrig, siehe „Behoben“. Die Schaltfläche steht auf der Geräteseite der Wärmepumpe unter *Konfiguration* und rechnet die Zeit vor der Einrichtung neu, ohne die Werte seit der Einrichtung zu ändern.

### Behoben

- **AZ Heizen+WW viel zu niedrig, wenn der Stromzähler länger Statistik hat als die Wärmezähler.** Für die Zeit vor der Einrichtung zählte jede Stunde mit Strom, aber ohne Wärme als Stillstand, auch wenn die Wärmezähler damals noch gar keine Statistik hatten. Mit einem gemeinsamen Stromzähler, der seit Jahren zählt, neben Wärmemengenzählern seit einer Woche wurde so fast alles Stillstand: AZ Heizen und AZ Warmwasser stimmten, AZ Heizen+WW (mit Stillstand) fiel auf 0,02. Jetzt beginnt der Rückblick für zusammengehörige Zähler erst in der Stunde, ab der alle Statistik haben: Wärme und Strom einer Betriebsart, ein gemeinsamer Stromzähler mit allen Wärmezählern. Zähler je Betriebsart kürzen sich nur gegenseitig, eine kürzere Warmwasser-Statistik kürzt das Heizen nicht. (danke an MelleD, simon42-Forum)
- **Eigene Betriebsart neben einer Vorlage ohne eigene Wörter (Daikin P1P2MQTT).** Eine selbst angelegte Betriebsart-Entität mit „Heizung“/„Warmwasser“ wurde nicht verstanden: Alles zählte als „sonstige“, der Strom eines gemeinsamen Zählers landete nie bei Warmwasser, und die AZ Warmwasser blieb unbekannt. Vorlagen ohne eigene Wörter lesen eine solche Entität jetzt mit den Wörtern der manuellen Zuordnung. Ist kein Flag für Warmwasser oder Kühlen eingetragen, zählt die Betriebsart-Entität an dessen Stelle; ein „Heizen läuft“, das während der Warmwasserladung an bleibt, verdeckt sie nicht mehr. Ein eingetragenes Flag entscheidet weiter wie bisher. (danke an octek0815, simon42-Forum)

## 0.6.6 – 2026-11-11

### Neu

- **Preise mit Datum.** Im Zahnrad gibt es den eingeklappten Abschnitt *Preisänderung ab einem Datum*: Strompreis, Strom-Grundpreis, Gas-Arbeitspreis und Gas-Grundpreis ab einem Tag. Kosten und Gasvergleich rechnen dann mit dem Preis, der damals galt, auch im Rückblick: Ein neuer Gaspreis verändert die Ersparnis der Vorsaison nicht mehr. Die Preise im Formular gelten ab Beginn, eine Änderung lässt sich im selben Abschnitt wieder entfernen, und die Übersicht oben im Zahnrad nennt alle.

## 0.6.5 – 2026-11-10

- **Gasvergleich: Grundpreise nur für die Zeit mit Daten.** Der Gas-Grundpreis (und der Strom-Grundpreis eines eigenen Wärmepumpenzählers) wurde über die ganze Saison verteilt, auch wenn die Zähler erst seit ein paar Tagen Langzeitstatistik haben. Dann stand der Grundpreis von Monaten gegen die Wärme weniger Tage, und die „Ersparnis ggü. Gaskessel“ war zu hoch (Beispiel: 61 € Grundpreis gegen 9 Tage Wärme statt rund 4 €). Jetzt zählen beide ab der ersten Stunde mit Daten. Mit Zählern, die die ganze Saison abdecken, ändert sich nichts.

## 0.6.4 – 2026-11-10

- **Gütegrad: Winter immer November bis März, auch bei anderem Saisonbeginn.** Die Winterwerte (`winter`, `previous_winter`, mit dem Feldtest verglichen) lagen bisher innerhalb der Saison. Bei einem Saisonbeginn im Januar fielen so Januar bis März aus beiden heraus: Der vorige Winter hatte nur November und Dezember, der laufende fing erst im November an. Jetzt ist `winter` der Winter des laufenden Heizjahrs (Juli bis Juni) und `previous_winter` der davor, unabhängig vom Saisonbeginn. Mit dem vorgegebenen Saisonbeginn im Juli ändert sich nichts. Anlass: Rückmeldung aus dem simon42-Forum.

## 0.6.3 – 2026-11-10

- **Gütegrad: „ohne Rücklauf, eher zu hoch“ erst, wenn es etwas ausmacht.** Der Hinweis kam schon, wenn in der ganzen Saison ein einziger Tag oder im Rückblick eine einzige Stunde ohne Rücklauf gerechnet war, etwa bei einer Lücke in der Statistik des Rücklaufs, auch an Anlagen mit Rücklauf. Jetzt zählt der Anteil der Wärme: `sink: flow_only` und der Hinweis in der Karte erst ab einem Zehntel der Wärme (darunter liegt der Gütegrad höchstens etwa 0,7 % zu hoch). Neue Attribute `flow_only_days` (Tage mit Wärme ohne Rücklauf) und `flow_only_percent` (Anteil der Wärme). Anlass: Rückmeldung aus dem simon42-Forum.
- **Zahnrad: Hinweis zur Langzeitstatistik nennt Vor- oder Rücklauf.** Bisher hieß es „Vor- oder Rücklauf ohne Langzeitstatistik“, ohne zu sagen, welcher, und mit der Folge für den Vorlauf auch dann, wenn nur der Rücklauf fehlte. Jetzt: „Vorlauf ohne Langzeitstatistik (keine state_class): kein Vorlauf bei 0 °C, Gütegrad erst ab der Einrichtung.“ bzw. „Rücklauf ohne Langzeitstatistik (keine state_class): Gütegrad vor der Einrichtung nur mit dem Vorlauf (eher zu hoch).“ Anlass: Rückmeldung aus dem simon42-Forum.
- **Abschnitt „Sonderzähler“: Beschreibung passt zu 0.6.2.** Sie nannte noch Zähler für Laufzeit *und* Starts im Heizbetrieb; für den Rückblick reicht seit 0.6.2 die Laufzeit allein.

## 0.6.2 – 2026-11-10

- **„Kleinste Heizleistung“ sagt, was gemeint ist.** Die Hilfe zum Feld nennt jetzt „Wärmeleistung in kW aus dem Datenblatt (z. B. „Min. Heizleistung A15W35“), nicht der Stromverbrauch“. Mit dem kleinsten gemessenen Stromverbrauch (etwa 0,8 kW statt 6,9 kW Wärme) lag die Erwartung, ab wann die Wärmepumpe durchlaufen sollte, viel zu warm. Bestehende Einträge: unter *Einstellungen* prüfen. Anlass: Rückmeldung aus dem simon42-Forum.
- **Daikin (P1P2MQTT): „Läuft durch unter“ gleich nach dem Update, auch für die Zeit davor.** Der Rückblick brauchte bisher Laufzeit- **und** Startzähler im Heizbetrieb; P1P2MQTT zählt die Starts aber nur gesamt, deshalb begann die Tabelle erst mit der Einrichtung („noch zu wenige Stunden“). Jetzt reicht der Laufzeitzähler: Die Tage aus dem Rückblick zählen für den Laufzeitanteil und „Läuft durch unter“, Starts je Tag, Minuten je Start und „Kurzläufe ab“ kommen weiter nur aus Tagen mit bekannten Starts. Die P1P2MQTT-Vorlage trägt `Hours_Compressor_Heating` selbst ein; bestehende Einträge: unter *Neu konfigurieren* im Abschnitt „Ein Zähler für alle Betriebsarten, Sonderzähler“ als „Laufzeit Kompressor Heizen“ eintragen. Das Feld bietet jetzt auch Zähler ohne Geräteklasse an (Einheit h, min, s oder d), und ein Zähler mit `state_class: measurement` wie bei P1P2MQTT funktioniert auch (Stundenänderung aus dem Stunden-Maximum, in derselben Statistik-Abfrage). Anlass: Rückmeldung aus dem simon42-Forum.

## 0.6.1 – 2026-11-09

- **Zahnrad: Hinweis auf Temperaturen ohne Langzeitstatistik.** Hat die Außen-, Vor- oder Rücklauftemperatur keine `state_class` (etwa selbst angelegte Modbus- oder Template-Sensoren), führt Home Assistant für sie keine Langzeitstatistik – dann fehlen AZ-Kennlinie, Heizlast und Gradtage bzw. „Vorlauf bei 0 °C“, und der Gütegrad hat keinen Rückblick, ohne dass man sah, warum. Die Übersicht oben im Zahnrad sagt es jetzt unter „Was fehlt“ („Außentemperatur ohne Langzeitstatistik (keine state_class): keine AZ-Kennlinie, Heizlast und Gradtage.“). Abhilfe: beim Sensor `state_class: measurement` setzen; die Statistik beginnt dann ab da. Anlass: Rückmeldung per PN aus dem simon42-Forum.
- **Neu konfigurieren: Sonderzähler-Abschnitt bleibt eingeklappt.** Seit 0.6.0 trägt die EMS-ESP-Vorlage die Zähler „Laufzeit Kompressor Heizen“ und „Kompressorstarts Heizen“ ein (für den Rückblick der Laufzeit je Außentemperatur). Dadurch klappte der Abschnitt „Ein Zähler für alle Betriebsarten, Sonderzähler“ bei jedem EMS-ESP-Eintrag auf. Diese zwei Zähler öffnen ihn nicht mehr; ein echter Sonderzähler schon. Anlass: eigene Prüfung.
- **Karte „Takte“: Diagramm ohne Sommer.** Das Diagramm „Laufzeit Heizen je Außentemperatur“ endet eine Klasse über der wärmsten mit Heizbetrieb, statt bis 35 °C nur Nullen zu zeigen.

## 0.6.0 – 2026-11-09

- **Behoben: „Quelle nicht erreichbar“ für den Durchfluss bei EMS-ESP 3.9.** Bosch- und Buderus-Wärmepumpen melden den Durchfluss erst ab etwa 900 l/h. EMS-ESP 3.8 zeigte darunter −1 (seit 0.4.12 als „kein Wert“ behandelt), EMS-ESP 3.9 macht die Entität dann „nicht verfügbar“. Wärmewacht hielt das nach einer Stunde für eine ausgefallene Quelle und meldete den Reparaturhinweis „Quelle nicht erreichbar“. Beim Durchfluss heißt „nicht verfügbar“ jetzt nur „kein Messwert“: kein Hinweis, Mittelwert und „Durchfluss 0 beim Heizen“ wie bei unbekannt. Für alle anderen Entitäten bleibt der Hinweis. Anlass: Rückmeldung aus dem simon42-Forum.
- **Neu: Laufzeit und Takten je Außentemperatur.** Zwei neue Sensoren zeigen, wo auf der Temperaturskala die Wärmepumpe durchläuft und wo sie taktet: **„Läuft durch unter“** (unter dieser Außentemperatur heizt der Kompressor mindestens 90 % der Zeit) und **„Kurzläufe ab“** (ab dieser Außentemperatur sind die Läufe im Mittel kürzer als die Kurzlauf-Grenze). Dazu je 2-K-Klasse des Stundenmittels draußen die Stunden, der Laufzeitanteil im Heizbetrieb, die Starts je Tag und die Minuten je Start (Attribut `classes`), und mit Heizlast und „Kleinste Heizleistung“ die Erwartung, ab wann sie durchlaufen sollte. Die Karte „Takte“ zeigt beides als Kacheln und den Laufzeitanteil als Diagramm. Das erklärt Takten, statt es nur zu zählen: „Kurzläufe ab 8 °C“ führt direkt zu Heizgrenze, Hysterese oder Sommerbetrieb. Bei einer modulierenden Wärmepumpe heißt Durchlaufen nur „taktet nicht“, nicht „volle Leistung“. **Rückblick:** Das Tagebuch sammelt die Klassen ab dem Update für jede Quelle mit Kompressor; die Zeit davor kommt aus den Zählern „Laufzeit Kompressor Heizen“ und „Kompressorstarts Heizen“ der Wärmepumpe und ihrer Langzeitstatistik. Die EMS-ESP-Vorlage trägt sie selbst ein (`uptimecompheating`, `heatingstarts`); bei eigener Zuordnung stehen die Felder im eingeklappten Abschnitt „Ein Zähler für alle Betriebsarten, Sonderzähler“. An einer EMS-ESP-Anlage stimmten die Zähler mit den beobachteten Läufen auf 1 % (Laufzeit) und genau (Starts) überein. Die Zähler liest die tägliche Auswertung in derselben Statistik-Abfrage wie Vor- und Rücklauf; das Tagebuch wird ein paar Bytes je Tag größer, kein zusätzliches Speichern. Anlass: eigene Prüfung.
- **Neu: „Was bringt eine tiefere Heizkurve?“** Der Gütegrad sagt jetzt auch, wie viel Heizstrom eine um 1, 2 oder 3 K tiefere Heizkurve gespart hätte, in kWh und Prozent, mit festem Strompreis auch in Euro (Attribute `lower_flow_kwh`, `lower_flow_percent`, `price_eur_per_kwh`; für die Vorsaison unter `previous_season`). Gerechnet je Tag mit dem eigenen Gütegrad: gleiche Wärme, Vor- und Rücklauf um k tiefer. Die Karte „Analyse“ zeigt „Heizkurve 2 K tiefer“ als Kachel, für die ganze Vorsaison, wenn es sie gibt. Der häufigste Rat zur Effizienz, jetzt mit einer Zahl für die eigene Anlage; zur Einordnung: im Mittel von 708 Wärmepumpen 2,6 % weniger Strom je Kelvin (Brudermueller u. a., Nature Communications 2025). Ob die Räume warm bleiben, weiß Wärmewacht nicht, und es ändert nichts an der Heizung.
- **Neu: „Starts gesamt“ korrigieren, wenn die Wärmepumpe keinen Startzähler liefert.** Ohne Startzähler zählt Wärmewacht die Starts selbst, bisher aber erst ab der Einrichtung. In den Einstellungen (eingeklappt unter „Grenzen und Auswertung“) steht jetzt „Starts gesamt (Stand jetzt, z. B. vom Display der Wärmepumpe)“ mit dem aktuellen Stand: die Zahl vom Display eintragen, Wärmewacht zählt ab da weiter. Jederzeit wieder korrigierbar. Mit einem Startzähler der Wärmepumpe erscheint das Feld nicht. Anlass: Rückmeldung aus dem simon42-Forum.
- **Karte: Monatsdiagramm auf dem Handy lesbar.** Das Diagramm wurde immer 560 Punkte breit gezeichnet und auf die Kartenbreite verkleinert; auf einem Handy schrumpfte die Schrift so auf etwa 6 px. Jetzt zeichnet die Karte es in ihrer eigenen Breite (höchstens wie bisher) und neu, wenn sich die Breite ändert, etwa beim Drehen des Handys. Auf breiten Bildschirmen bleibt alles, wie es war. Anlass: Ansicht in der eigenen Anlage.

## 0.5.0 – 2026-11-09

- **Neu: Gütegrad Heizen.** Der Sensor „Gütegrad Heizen Saison“ zeigt, wie gut die Wärmepumpe aus ihren Temperaturen etwas macht: Arbeitszahl Heizen geteilt durch die bestmögliche (Carnot) bei derselben Außentemperatur und demselben Mittel aus Vor- und Rücklauf. Wetter und Heizkurve sind damit herausgerechnet, ein kalter Monat oder eine steile Heizkurve drücken die Arbeitszahl, aber kaum den Gütegrad. So wird vergleichbar, was die Arbeitszahl allein nicht sagt: Monat gegen Saison, Saison gegen Vorsaison, die eigene Anlage gegen den Feldtest. Zum Vergleich steht der Wert von Fraunhofer ISE dabei (WP-QS im Bestand, Luft/Wasser, Heizbetrieb November bis März: 0,32 bis 0,44, im Mittel 0,39). Weil Übergangsmonate mit wenig Last den Wert drücken, steht der Winter (November bis März) zusätzlich als Attribut da, und die Karte „Analyse“ vergleicht ihn mit dem Feldtest („Winter 0,33 · Feldtest Nov–März 0,32–0,44“). Gerechnet wird je Tag im Heizbetrieb aus dem Tagebuch und nach Wärme gewichtet; Tage mit Heizstab zählen nicht. Dafür merkt sich das Tagebuch seit diesem Update auch die Außentemperatur im Heizbetrieb. Tage davor rechnet Wärmewacht aus der Langzeitstatistik nach, aus den Stunden, in denen nur geheizt wurde, deshalb stehen Saison und Vorsaison gleich nach dem Update da (an einer Anlage mit langen Laufzeiten höchstens 1,4 % Abweichung zur Rechnung im Heizbetrieb). Dafür liest die tägliche Auswertung den Rücklauf in derselben Statistik-Abfrage wie den Vorlauf mit. Braucht Betriebsart, Vorlauf und Außentemperatur; ohne Rücklauf zählt der Vorlauf allein, der Wert liegt dann etwas zu hoch, die Karte sagt es. Kein Alarm, keine zusätzliche Statistik-Abfrage (nur eine Reihe mehr in einer bestehenden), kein zusätzliches Speichern. Quellen und Rechnung: `docs/GESUNDHEITSCHECK.md` 4.14.

## 0.4.12 – 2026-11-09

- **Neu: Warnung bei einem Kompressor, der nur Text meldet.** Wählt man als Kompressor einen Status-Sensor (etwa „state_4“ bei Genvex Connect/Nilan), erkennt Wärmewacht nie einen Lauf und zählte bisher stillschweigend nichts. Einrichtung und *Neu konfigurieren* lehnen so eine Entität jetzt ab („Der Kompressor meldet einen Text statt an/aus oder einer Zahl …“); „unbekannt“ oder „nicht verfügbar“ beim Einrichten zählt nicht als Text. Bestehende Einträge bekommen den Reparaturhinweis **„Kompressor ohne auswertbaren Wert“** mit dem gemeldeten Wert; er verschwindet, sobald der Kompressor an/aus oder eine Zahl meldet. Anlass: Rückmeldung in Issue #4.
- **Negativer Durchfluss gilt als „kein Wert“.** Ein Durchfluss unter 0 ist nie ein Messwert, egal aus welcher Quelle. Bisher nahm Wärmewacht ihn als „kein Durchfluss“: Nach 15 Minuten Heizen kam der Reparaturhinweis „Durchfluss 0 beim Heizen“, und der mittlere Durchfluss für „Durchfluss plausibel“ wurde zu klein. Jetzt zählt er wie „nicht verfügbar“ weder für den Hinweis noch für den Mittelwert; ein echter Durchfluss 0 meldet sich weiter. Gesehen bei EMS-ESP 3.8.x: Bosch- und Buderus-Wärmepumpen melden den Durchfluss (`pc0flow`) erst ab etwa 900 l/h, darunter zeigt EMS-ESP −1 l/h. Behoben ist das in EMS-ESP 3.9.0 (EMS-ESP-Issue #3385), dort heißt es dann „unbekannt“. Anlass: Rückmeldung aus dem simon42-Forum.
- **HeishaMon (Panasonic Aquarea): Speichertemperatur wird jetzt vorbelegt.** Die Vorlage füllt „Warmwassertemperatur“ mit der Ist-Temperatur des Speichers (`…main_dhw_temp`, HeishaMon `DHW_Temp`). Bisher blieb das Feld leer, damit fehlten die Werte je Warmwasserladung. Bestehende Einträge: unter *Neu konfigurieren* eintragen. Anlass: Rückmeldung in Issue #1.

## 0.4.11 – 2026-11-09

- **„Zähler stehen still“ ohne Fehlalarm nach dem Update auf 0.4.10.** Wer 0.4.10 nach einer falsch gebuchten Nacht mitten am Tag installiert, hat beim Bosch-HomeCom-Eintrag noch den Endstand des Vortags als Basis; die Werte des Tages bleiben darunter und galten als Stillstand. Die Prüfung schaut jetzt auf den zuletzt gelesenen Wert: Steigt er, steht der Zähler nicht still. Gebucht wird wie in 0.4.10 (der Tag kommt in der Nacht danach, ab dem ersten Tag über dem Vortag ist alles wieder normal).

## 0.4.10 – 2026-11-09

- **Behoben: Bosch HomeCom ab 1.6.2 – der neue Tag wurde nicht gebucht, Hinweis „Zähler stehen still“.** Bosch HomeCom liefert seit Version 1.6.2 nach Mitternacht erst die letzte Stunde des Vortags (z. B. 00:41: 5,25 kWh nach 4,95) und springt danach auf den neuen Tag (00:42: 0,0). Wärmewacht hielt den späten Vortageswert für den ersten Wert des neuen Tages: Es buchte den ganzen Vortag noch einmal, hielt danach jeden Wert unter diesem Stand für einen Rücksprung und buchte bis dahin nichts – nach 6 Stunden Lauf meldete es „Zähler stehen still“. Jetzt erkennt Wärmewacht den Rest des Vortags (ein Anstieg kurz nach Mitternacht, höchstens 3 Stunden nach dem letzten Wert) und bucht nur ihn; der neue Tag beginnt mit dem Sprung auf den neuen Tageswert. Der Rückblick war nicht betroffen. Zählt ein Eintrag zum Update-Zeitpunkt schon falsch, rückt sich das um Mitternacht von selbst zurecht; der Hinweis verschwindet, sobald der Zähler wieder als steigend erkannt wird. Anlass: eigene Anlage.
- **Viessmann ViCare nicht mehr Beta.** Geprüft an einer echten Vitocal 151-A (E3-Regler): Alle Zuordnungen der Vorlage stimmen, die Tageswerte für Strom Heizen und Warmwasser kommen an (Dank an den Nutzer aus Issue #1). In der Einrichtung steht sie deshalb jetzt ohne „(beta)“. Ältere Vitotronic-Regler und geteilte Anlagen (Vitocal 200-A) beruhen weiter auf dem Quellcode. Home Assistant liefert bei ViCare weiter keine erzeugte Wärme, also keine Arbeitszahlen.
- **Einstellungen: Hinweis zur PV-Aufteilung klarer.** Sind Einspeise-, PV- oder Batteriezähler aus Tarifwacht oder Einspeisewacht vorbelegt, sagt der Hinweis jetzt auch, dass die Aufteilung erst mit dem Netzbezug-Zähler beginnt. Den schlägt Wärmewacht bewusst nicht vor, weil sonst jedes Speichern die Aufteilung einschalten würde; bisher konnte man meinen, mit den vorbelegten Zählern sei sie schon an. Die Zusammenfassung oben nennt „Starts/Tag“ nur noch, wenn eine Grenze eingetragen ist (bisher „– Starts/Tag“). Anlass: eigene Prüfung.
- **Zusammenfassung im Zahnrad mit Überschriften wie in den anderen Wachten:** oben „Eingerichtet“, darunter „Was fehlt“ (ohne Doppelpunkt), nur wenn etwas fehlt. Inhalt unverändert.

## 0.4.9 – 2026-11-09

- **Behoben: Stillstand zu groß ohne Kompressor bei einem Wärmezähler in ganzen kWh.** Ohne „Kompressor läuft“ entscheidet die Wärme, ob Strom Lauf oder Stillstand ist: Lauf nur, wenn die Wärme der Betriebsart seit dem letzten Stromwert stieg. Ein Wärmezähler in 1-kWh-Schritten (etwa ein Wärmemengenzähler über wM-Bus) steigt aber nur alle ein, zwei Stunden, der Strom meldet sich alle paar Minuten – fast der ganze Laufstrom zwischen zwei Wärmeschritten landete im Stillstand, „AZ Heizen“ war zu hoch. Jetzt zählt Strom bis 2 Stunden nach dem letzten Wärmeschritt derselben Betriebsart als Lauf, dasselbe Fenster wie seit Kurzem im Rückblick. Mit „Erzeugte Wärme gesamt“ gilt ein Wärmeschritt nur für die Betriebsart, der er zugerechnet wurde. Zähler mit Nachkommastellen und Einträge mit Kompressor bleiben, wie sie sind. Rest: Nach mehr als 2 Stunden Pause zählt der Strom bis zum ersten Wärmeschritt weiter als Stillstand, echter Stillstand kurz nach einem Lauf als Lauf. Die Zusammenfassung im Zahnrad nennt das jetzt unter „Was fehlt“ („Ohne Kompressor zählt bei einem Wärmezähler in ganzen kWh ein Teil des Laufstroms als Stillstand – Kompressor eintragen, wenn vorhanden.“). Kein zusätzliches Speichern, keine zusätzliche Abfrage. Schon gebuchter Strom ändert sich nicht. Anlass: eigene Prüfung.
- **Behoben: Rückblick mit „Strom Kompressor gesamt“ und einem Wärmezähler in ganzen kWh.** Zählt die Wärme ein Zähler in 1-kWh-Schritten (etwa ein Wärmemengenzähler als „Erzeugte Wärme gesamt“ oder „Erzeugte Wärme Heizen“) und der Strom nur ein Zähler für alle Betriebsarten, buchte Wärmewacht vor der Einrichtung jede Stunde ohne Wärmeschritt ganz als Stillstand – auch mitten im Lauf. Betroffen war alles, was aus der Langzeitstatistik rechnet: Rückblick, Bericht für Zeiten vor der Einrichtung und die Statistik der eigenen Sensoren. „AZ Heizen“ (ohne Stillstand) war dadurch zu hoch, „AZ Heizen+WW“ (mit Stillstand) stimmte. Beispiel: 0,6 kWh Wärme und 0,15 kWh Strom je Stunde, 10 Stunden Lauf – 0,6 der 1,5 kWh Strom landeten im Stillstand, AZ Heizen 6,67 statt 4. Jetzt gilt für den Gesamt-Stromzähler dieselbe Regel wie schon für den Strom je Betriebsart: Strom binnen 2 Stunden vor oder nach einem Wärmeschritt zählt als Lauf, nur weiter weg als Stillstand. Gleiches gilt, wenn der Gesamt-Stromzähler selbst in ganzen kWh zählt. Zähler mit Nachkommastellen (0,01 kWh) bleiben, wie sie sind. Kein zusätzliches Lesen der Statistik. Bestehende Einträge: nach dem Update einmal **Rückblick neu berechnen** drücken (die schon geschriebene Statistik der eigenen Sensoren ändert das nicht). Im README steht jetzt auch: Wer einen bestehenden Eintrag unter *Neu konfigurieren* auf „Erzeugte Wärme gesamt“ umstellt, bei dem wird erst ab der Umstellung getrennt. Anlass: eigene Prüfung.
- **Statusmeldungen: kein Fehlalarm mehr vor dem Abtauen.** Meldet die Betriebsart eine Schutz- oder Störmeldung und beginnt binnen 10 Minuten danach eine Abtauung, zählt die Meldung nicht mehr für den Befund „Auffällige Statusmeldungen“. Manche Regelungen (etwa Dimplex-artige) melden „Durchflussüberwachung“ fast immer direkt vor dem Abtauen, bei laufendem Kompressor – eine normale Schutzphase, die den Befund bei jeder Abtauung auslöste. Dieselbe Meldung mitten im Heiztakt zählt weiter, ebenso eine, nach der die Abtauung erst später beginnt. Eine Schutzmeldung zählt deshalb erst 10 Minuten nach dem Annehmen; eine beim Neustart noch wartende entfällt. In der Diagnose zählt das Ereignis `status:before_defrost`. Anlass: Rückmeldung aus dem simon42-Forum.

## 0.4.8 – 2026-11-08

- **Neu: Zusammenfassung oben in den Einstellungen.** Das Zahnrad-Formular zeigt zuerst in ein paar Zeilen, was der Eintrag liest und wie er rechnet: Vorlage oder eigene Zuordnung, Wärme- und Stromzähler je Betriebsart (eigener Zähler oder „gesamt“), Kompressor, Betriebsart und Startzähler, Außen-, Vor- und Rücklauftemperatur, Strompreis (fest oder Sensor), PV-Aufteilung (aus, anteilig, Wärmepumpe zuerst) und die Grenzen. Darunter steht unter „Was fehlt“ nur, was eine Folge hat, etwa „Kein Einspeise- und PV-Zähler: die PV-Aufteilung rechnet nur „Wärmepumpe zuerst aus dem Netz““ oder „Keine Betriebsart: keine Abtauungen, keine Spreizung, kein mittlerer Vorlauf“. Bei Gas- und Ölheizungen: Zähler oder Ablesung, Außentemperatur und Vorlauf, Preis, Nutzungsgrad, Normaußentemperatur, und etwa „Gesamtzähler ohne Warmwasserzähler und ohne Haken „Vorlauffühler sitzt im Heizkreis“: kein Vorlauf bei 0 °C“. Keine neuen Felder; die Zusammenfassung ist deutsch oder englisch nach der Sprache von Home Assistant. Anlass: eigene Prüfung.
- **Kurzer Zählerfehler kostet keine Energie mehr.** Meldet ein Zähler einen falschen, viel zu hohen Wert und fällt danach zurück (etwa Wh als kWh: 107 → 109.851,5 → 110,131 kWh), verwarf Wärmewacht den Sprung und nahm den Rückfall als Neustart des Zählers – die echten 3,131 kWh dazwischen fehlten. Jetzt bucht Wärmewacht beim Rückfall den echten Zuwachs seit dem Wert vor dem Sprung (abzüglich dessen, was in der Zwischenzeit schon gezählt wurde), wenn er für die vergangene Zeit plausibel ist. Fällt der Zähler unter den Wert vor dem Sprung (echter Neustart, neuer Zähler), bleibt es wie bisher. Gewartet wird höchstens einen Tag. In der Diagnose zählt das Ereignis `recovered`. Anlass: Fund an einem Zähler in Tarifwacht.
- **Einstellungen aufgeräumt: oben nur noch Strompreis und Normaußentemperatur.** Alles Weitere steht in Abschnitten, die eingeklappt beginnen: „Weitere Preise und Gasvergleich“ (Strompreis-Sensor, Grundpreise, Gaspreis), „Eigene PV und Batterie in den Kosten“ (Netzbezug-, Einspeise-, PV- und Batteriezähler, Einspeisevergütung), „Heizleistung laut Datenblatt“ und „Grenzen und Auswertung“ (Kurzlauf, kritischer Lauf, Starts pro Stunde und Tag, Heizstab bei milder Witterung, Effizienz gesunken, Desinfektion, Mindeststrom, Saisonbeginn). Bisher standen bis zu 23 Felder auf einmal da. Aufgeklappt ist ein Abschnitt nur, wenn eine Fehlermeldung ihn betrifft oder ein Vorschlag aus Tarifwacht oder Einspeisewacht darin steht. Speichern, ohne einen Abschnitt aufzuklappen, lässt seine Werte, wie sie sind; gespeichert wird alles wie bisher, bestehende Einstellungen gelten unverändert. In der Einrichtung und unter *Neu konfigurieren* stehen die seltenen Zähler (Wärme, Kompressorstrom und Heizstab gesamt, Strom Abtauen und Stillstand) jetzt im eigenen eingeklappten Abschnitt „Ein Zähler für alle Betriebsarten, Sonderzähler“ statt unter „Betrieb“; wer einen davon nutzt, sieht den Abschnitt aufgeklappt. Anlass: eigene Prüfung.
- **Neu: „Erzeugte Wärme gesamt (Zähler)“ – ein Wärmemengenzähler für Heizen und Warmwasser.** Für Anlagen, deren Wärme nur ein Zähler misst, etwa zwischen Wärmepumpe und Pufferspeicher, der oben auch das Warmwasser für eine Frischwasserstation lädt. Das Feld steht in der Einrichtung und unter *Neu konfigurieren* im eingeklappten Abschnitt „Ein Zähler für alle Betriebsarten, Sonderzähler“; zusammen mit der Wärme je Betriebsart lehnt das Formular es ab („Wärme entweder je Betriebsart oder als ein Zähler für alle“). Wärmewacht bucht jeden Anstieg auf die laufende Betriebsart, beim Abtauen und beim Pumpennachlauf nach dem Kompressorstopp auf die zuletzt gelaufene – wie den Kompressorstrom gesamt. Für Warmwasser braucht es die Betriebsart, ohne sie zählt alles zum Heizen. Kühlen braucht weiter einen eigenen Zähler; was der Gesamtzähler beim Kühlen zählt, bucht Wärmewacht nicht (Diagnose `heat_total_not_booked`). Vor der Einrichtung kennt die Langzeitstatistik keine Betriebsart: Rückblick und Statistik der eigenen Sensoren teilen die Wärme einer Stunde nach dem Strom je Betriebsart derselben Stunde auf; gibt es auch nur einen Stromzähler, zählt die Zeit vor der Einrichtung zum Heizen. Anlass: Rückmeldung aus dem simon42-Forum.
- **Neu: Befund „Auffällige Statusmeldungen“.** Meldet die Betriebsart-Entität Texte, die Wärmewacht keiner Betriebsart zuordnet (bisher nur „sonstige“), zählt Wärmewacht jetzt, wie oft jeder Text in den letzten 7 Tagen (heute mitgezählt) neu angenommen wurde, und teilt die Texte ein: **Schutz- und Störmeldungen** (Wörter wie Störung, Alarm, Fehler, Durchfluss, Niederdruck, Hochdruck, Frostschutz, Taupunkt, Einsatzgrenze, Sicherung, Abschaltung; englisch error, fault, pressure, low flow …), **normales Warten** (EVU/Netzbelastung, Sperre, Schaltspielsperre, Mindeststandzeit, Spülen, Primärpumpenvorlauf, Standby …) und nicht zugeordnete. Ab 3 Schutz- oder Störmeldungen in 7 Tagen ist der neue Binärsensor „Auffällige Statusmeldungen“ an, der Befund-Sensor „Befund Statusmeldungen“ steht auf „Auffällig“, die Gesundheitskarte zeigt etwa „Durchflussüberwachung 12× in 7 Tagen“, und der Blueprint „Befund melden“ meldet es in Worten. Warten ist nie ein Befund. Attribute: `entries_7d`, `most_frequent`, `most_frequent_count`, `protection`, `waiting`, `unclassified` (je Text die Anzahl), `days_observed`, `threshold_entries`. Gezählt wird ab dem Update, ohne Rückblick; bis 7 Tage beobachtet sind, steht der Befund ohne Treffer auf „Zu wenige Tage“. Ein Neustart (unavailable → derselbe Text) zählt nicht als neue Meldung. Nur mit einer Betriebsart-Entität. Die Zählung liegt in der kleinen Live-Datei und wird mit ihr gespeichert, ohne zusätzliche Schreibvorgänge. Anlass: Rückmeldung aus dem simon42-Forum (Durchflussüberwachung bei jedem Heiztakt).
- **Neu: Anteil eigener Strom je Betriebsart.** Mit Netzbezug-Zähler (Aufteilung seit 0.4.7) sagen die Kosten-Sensoren jetzt auch, wie viel des Stroms fürs Heizen, fürs Warmwasser und fürs Kühlen aus eigener PV oder Batterie kam: Attribute `own_share_by_mode` (Anteil 0 bis 1 je Betriebsart, unter dem Mindeststrom einer Arbeitszahl unbekannt), `kwh_own_by_mode` und `kwh_from_grid_by_mode`, dazu der Stillstand als `standby`. Jede Stunde gibt ihren Netzanteil allen Betriebsarten dieser Stunde, so bekommt Warmwasser mittags aus PV einen hohen, Heizen nachts aus dem Netz einen kleinen Anteil. Die Karte „Kosten“ zeigt es unter „Strom Monat“ und „Strom Saison“ („eigen: Heizen 31 %, WW 58 %“). Kein zusätzliches Lesen der Statistik: Wärmewacht nutzt die Stunden, die es für die Kosten ohnehin liest. Anlass: Idee aus dem EMS-ESP Manager (Warmwasser mit PV-Überschuss).
- **Neu: „Vorlauffühler sitzt im Heizkreis (hinter Puffer oder Mischer)“ für Gas- und Ölheizungen.** Ein Haken in der Einrichtung und unter *Neu konfigurieren*, gleich unter der Vorlauftemperatur. Misst der Fühler den Vorlauf des Heizkreises statt des Kesselaustritts, heben ihn Warmwasserladungen nicht: „Vorlauf bei 0 °C“ braucht dann keinen Warmwasser-Zähler mehr (bisher unbekannt mit `flow_needs_dhw_counter`). Weil mit Pufferspeicher und Solarthermie Brenner und Heizkreis zu verschiedenen Zeiten laufen, zählen dann die Stunden, in denen der Heizkreis lief (Vorlauf im Stundenmittel ab 25 °C, an Tagen unter 15 °C draußen), alle gleich gewichtet, statt der Stunden mit Gas. Rückwirkend aus der Langzeitstatistik wie bisher. Neues Attribut `flow_selection` (`heating_circuit` oder `heating_heat`) an beiden Vorlauf-Sensoren; die Karte „Gas- und Ölheizung“ nennt beim fehlenden Warmwasser-Zähler jetzt auch den Haken. Ohne Haken bleibt alles wie bisher. Anlass: Rückmeldung aus dem simon42-Forum.
- **Unplausible Stunden aus der Langzeitstatistik fallen heraus, auch der Rücksprung.** Meldet ein Zähler kurz einen falschen Wert (etwa Wh als kWh: 107 → 109.851,5 → 110,131 kWh), bucht Home Assistant den Sprung und danach den Rückfall als neuen Zählerzyklus mit dem ganzen Zählerstand. Wärmewacht ließ Sprünge über der Höchstleistung schon weg (Wärmepumpe 75 kWh, Gas/Öl 100 kWh je Stunde), den Rückfall aber nur, wenn der Zählerstand selbst darüber lag. Jetzt fällt die Stunde des Rückfalls immer heraus, auch wenn der falsche Wert ein paar Stunden stand – im Rückblick vor der Einrichtung, bei den Stundenwerten der Quelle, bei Gas- und Ölzählern. Die Zähler des Hauses (Netzbezug, Einspeisung, PV, Batterie) hatten keine Obergrenze: Ein Sprung des PV-Zählers machte den Strom der Wärmepumpe in dieser Stunde zu eigenem. Jetzt zählen Stunden über 150 kWh, unter 0 und der Rückfall als Netzstrom; neues Attribut `hours_implausible` an den Kosten-Sensoren, beim Gas in der Diagnose. Die Grenzen gelten je Stunde seit der vorigen Statistikzeile: Nach einer Pause von Home Assistant steckt der ganze Verbrauch der Pause in der ersten Zeile danach, und die fällt nicht mehr heraus. Gleiche Regel wie in Tarifwacht und Einspeisewacht. Anlass: Fund an einem Zähler in Tarifwacht.

## 0.4.7 – 2026-11-08

- **Neu: Strom aus eigener PV und Batterie in den Kosten.** In den Einstellungen unter „Kosten und Gasvergleich“ gibt es jetzt Netzbezug-, Einspeise-, PV- und Batteriezähler und die Einspeisevergütung. Mit dem Netzbezug-Zähler kostet Strom, den die Wärmepumpe nicht aus dem Netz nimmt, die Einspeisevergütung statt den Netzpreis – je Stunde aus der Langzeitstatistik, auch im Rückblick. Mit Einspeise- und PV-Zähler rechnet Wärmewacht anteilig (die Wärmepumpe bekommt den Netzanteil des ganzen Hauses), nur mit dem Netzbezug „Wärmepumpe zuerst“ (der Netzbezug der Stunde geht zuerst an die Wärmepumpe). Stunden ohne Statistik eines Zählers zählen als Netzstrom. Die Arbeitszahlen ändern sich nicht. Neue Attribute der Kosten-Sensoren: `allocation`, `grid_share`, `kwh_from_grid`, `kwh_own`, `hours_all_grid`. Die Haus-Formeln stammen aus Tarifwacht. Anlass: Rückmeldung aus dem simon42-Forum.
- **Einstellungen: Vorschläge aus Tarifwacht und Einspeisewacht.** Gibt es einen Eintrag einer der beiden, schlägt das Formular einmal Einspeise-, PV- und Batteriezähler und die Einspeisevergütung vor, aus Tarifwacht auch den Strompreis-Sensor des aktuellen Tarifs (nur einen Gesamtpreis, nicht „Börsenpreis plus Aufschläge“), und sagt woher („Zähler vorbelegt aus Tarifwacht „Haus“ – bitte prüfen.“). Den Netzbezug-Zähler wählst du selbst, weil er die Aufteilung einschaltet. Ohne beide steht dort ein kurzer Hinweis auf die Schwester-Integrationen.
- **Starts pro Jahr: Lücken zählen nicht mehr gegen die Hochrechnung.** Bisher war die Hochrechnung unbekannt, sobald in den letzten 7 Tagen zusammen mehr als eine Stunde lang kein Kompressorstatus da war – nach einem mehrstündigen Cloud-Ausfall (etwa Bosch HomeCom) verschwand die Kachel für eine Woche. Jetzt rechnet Wärmewacht über die Stunden, in denen der Kompressorstatus bekannt war: Starts ÷ beobachtete Stunden × 24 × 365 (Beispiel: 31 Starts in 158 Stunden ≈ 1.719 im Jahr). Nötig sind mindestens 6 Tage (144 Stunden) beobachtet, sonst `starts_7d_reason: too_few_hours`. Neues Attribut `starts_7d_observed_hours`; die Kachel schreibt nach einer Lücke „aus 6,6 Tagen hochgerechnet“. Anlass: eigene Prüfung.
- **Hilfetexte der Kessel-Felder ohne MQTT-Namen.** Statt `boiler_nrgheat2`/`boiler_dhw_nrg2` stehen dort nur noch die Namen, die man in Home Assistant sieht (`…boiler_energy_heating_2`, `…boiler_dhw_energy_2`). Anlass: Rückmeldung aus dem simon42-Forum.

## 0.4.6 – 2026-11-08

- **Neu: Starts pro Jahr, hochgerechnet aus 7 Tagen, mit dem Fraunhofer-Feldtest zum Vergleich.** „Starts heute“ trägt jetzt die Attribute `starts_per_day_7d` (Mittel der letzten 7 vollständigen Tage), `starts_per_year_projected` (× 365) und `starts_field_class`: Einordnung in den Feldtest WP-QS des Fraunhofer ISE (51 Luft/Wasser-Wärmepumpen, Messjahr 2024) – `low_third` bis 2.000 Starts im Jahr (ein Drittel der Anlagen), `typical` bis 5.500 (90 % lagen darunter, etwa 15 am Tag), `top_10_percent` darüber. Das ist eine Orientierung, keine Prüfung: Eine Woche im Herbst oder Winter ist kein Jahr, „Auffälliges Takten“ schaltet davon nicht. Unbekannt, bis der Kompressor 7 volle Tage beobachtet ist (`starts_7d_days`, `starts_7d_reason`), oder wenn in den 7 Tagen mehr als eine Stunde lang kein Kompressorstatus da war. Die Karte „Takte“ zeigt die Hochrechnung als Kachel („≈ 4.380 · aus 7 Tagen hochgerechnet · Feldtest: üblich“). Anlass: Rückmeldung aus dem simon42-Forum.
- **Neu: Auffällig ab Starts pro Tag (optional).** Neben „Auffällig ab Starts pro Stunde über“ gibt es in den Einstellungen „Auffällig ab Starts pro Tag über“, Vorgabe leer (aus). Ist es gesetzt, machen mehr Starts in den letzten 24 Stunden „Auffälliges Takten“ und „Befund Takten“ auffällig – etwa für eine Wärmepumpe, die nur ein- und ausschaltet. Der Binärsensor sagt im Attribut `triggers`, was ihn ausgelöst hat (`starts_per_hour`, `critical_runs`, `starts_per_day`), dazu `starts_24h` und `starts_per_day_limit`; die Gesundheitskarte schreibt „5 Starts in 24 h (Grenze 4)“. Anlass: Rückmeldung aus dem simon42-Forum.
- **Neu: Strompreis aus einem Sensor.** Unter *Einstellungen → Kosten und Gasvergleich* gibt es „Strompreis-Sensor“ für dynamische Tarife (Tibber, Nordpool, EPEX Spot …) oder ein Template mit dem Jahrestarif, in ct/kWh, €/kWh oder €/MWh (andere Einheiten lehnt das Formular ab). Jede Stunde wird dann mit dem Stundenmittel des Sensors aus der Langzeitstatistik bewertet, auch der Rückblick vor der Einrichtung, soweit die Statistik des Sensors zurückreicht; die laufende Stunde mit seinem aktuellen Wert. Der Sensor braucht `state_class: measurement`, sonst nimmt Wärmewacht seine aufgezeichneten Zustände (so weit der Recorder sie aufhebt). Stunden ohne Preis rechnen mit dem festen Strompreis, wenn eingetragen, sonst bleiben die Kosten unbekannt. Die Kosten-Sensoren sagen im Attribut `price_source`, woher der Preis kam (`sensor`, `fixed`, `mixed`), dazu `average_price_eur_per_kwh`, `hours_fixed_price` und `hours_without_price`. Anlass: Rückmeldung aus dem simon42-Forum.
- **Neu: Blueprint „Befund melden“.** Meldet, wenn eine Prüfung auffällig wird – in der Glocke und auf Wunsch aufs Handy (oder an einen anderen Benachrichtigungsdienst), mit dem Befund in Worten („Effizienz gesunken: AZ Heizen 3,10 statt 3,60 bei gleichem Wetter in der Vorsaison“), auf Deutsch oder Englisch, auf Wunsch auch, wenn alles wieder in Ordnung ist. Import über den Knopf im README. Anlass: Rückmeldung aus dem simon42-Forum.
- **Karte „Wärme und Strom je Monat“: genau die letzten 12 Monate, die laufende Saison hervorgehoben.** Monate der laufenden Saison (wie die Zahlen darüber) in voller Farbe, die davor blasser, dazu eine dünne Linie mit „Saison 25/26“, wo die Saison beginnt. Die Überschrift sagt „(letzte 12 Monate)“; Monate ohne Daten bleiben als Lücke stehen.
- **Statistik vor der Einrichtung: eine Zeile für jede Stunde.** Den Rückblick vor der Einrichtung (und für später nachgetragene Zähler) schrieb Wärmewacht nur für Stunden mit Energie. Home Assistant rechnet die Summe eines Kalendermonats oder -jahres aber ab der Zeile direkt vor dessen Beginn; fehlte sie, ging in Statistik-Karten („Monat“, „Jahr“) die erste Änderung des Zeitraums verloren (Beispiel: Oktober 306,65 statt 313,25 kWh). Jetzt bekommt jede Stunde eine Zeile, Stunden ohne Energie mit der Summe davor, wie es Home Assistant selbst macht. Bestehende Einträge repariert das Update einmal, etwa 15 Minuten nach dem Start: Fehlende Stunden der eigenen Energie-Sensoren werden mit der Summe davor ergänzt, vorhandene Summen bleiben unverändert. Wie viele es waren, steht in der Diagnose (`history_gaps_filled`). Die eigenen Sensoren und Karten von Wärmewacht waren nicht betroffen. Anlass: eigene Prüfung.

## 0.4.5 – 2026-11-08

- **Statistik auch für später nachgetragene Zähler.** Wärmewacht schrieb die Zeit vor der Einrichtung nur einmal je Eintrag in die Statistik der eigenen Energie-Sensoren. Ein Sensor, der erst später entsteht, weil du unter *Neu konfigurieren* einen Zähler nachträgst (etwa die Wärme Warmwasser oder die Kesselzähler einer Hybridanlage), begann deshalb erst mit dem Nachtragen; Monatsbalken der Karte „Wärme und Strom je Monat“ und Statistik-Karten zeigten davor zu wenig. Jetzt bekommt jeder Sensor einmal seine Vergangenheit, auch wenn er später dazukommt: die Zeit vor der Einrichtung und die zwischen Einrichtung und Nachtragen, aus der Statistik seines Zählers, so weit sie zurückreicht. Das gilt für Wärme, Kesselwärme und Brennstoff und für Strom mit eigenem Zähler; Strom Stillstand und aus einem gemeinsamen Zähler aufgeteilter Strom bekommen nichts nach, weil diese Energie schon im Strom der anderen Sensoren steckte. Die Sensoren der Einrichtung bleiben unverändert, auch nach dem Update: Wärmewacht erkennt an der Statistik, welche schon versorgt sind, und schreibt nichts doppelt. Zähler, die du seit der Einrichtung nachgetragen hast, holt das Update beim ersten Start nach.
- **Betriebsart: „Heizung“ statt „Heizen“.** Bei manueller Zuordnung verstand Wärmewacht nur die Texte von EMS-ESP („Heizen“, „Warmwasser“, „Abtauen“ …). Ein eigener Status-Sensor mit „Heizung“ zählte als „sonstige“, und der Strom eines gemeinsamen Zählers blieb beim zuletzt erkannten Modus – nach einer Warmwasserladung landete so das ganze Heizen im Warmwasser. Jetzt versteht Wärmewacht auch gängige andere Namen: „Heizung“, „Heizbetrieb“, „Warmwasserbereitung“, „Warmwasserbetrieb“, „Trinkwasser“, „Trinkwarmwasser“, „Brauchwasser“, „Abtauung“, „Abtaubetrieb“, „Kühlung“, „Kühlbetrieb“ sowie `heat`, `cool`, `dhw`, `domestic hot water`, `defrosting`. Schon verbuchte Tage bleiben, wie sie sind. Anlass: Rückmeldung aus dem simon42-Forum.
- **README, ApexCharts-Beispiele:** Energiesignatur und AZ-Kennlinie ohne feste Obergrenze der y-Achse; Wochen über 4 kW bzw. Arbeitszahlen über 6 wurden abgeschnitten (die AZ-Kennlinie beginnt jetzt bei 1 statt 2). Anlass: Rückmeldung eines Nutzers.

## 0.4.4 – 2026-11-08

- **Heizlast auch ohne Vorsaison.** Heizlast je Kelvin, Heizlast bei Normaußentemperatur, Heizgrenze, Leistung je Heizlast und die Wochenpunkte der Energiesignatur kamen bisher nur aus der letzten *vollständigen* Saison. Wer die Statistik erst seit diesem Herbst hat, sah deshalb den ganzen Winter nichts. Jetzt nimmt Wärmewacht in diesem Fall die laufende Saison bis jetzt: Die Karte zeigt die Wochen dieses Winters, sobald sie da sind, in der Kachel, was noch fehlt („3 von 8 Wochen · 0 von 5 Frosttagen“), und die Werte, sobald die Daten reichen (8 Wochen, 10 K Spanne, 5 Frosttage, wie bisher). Reicht die Vorsaison, bleibt alles wie gehabt. Neues Attribut `season` (`previous` oder `current`); `start` und `end` nennen den Zeitraum, die Karte schreibt „Laufende Saison“ dazu. Die Aktion „Heizlast“ rechnet ohne Zeitraum über denselben. Anlass: Rückmeldung eines Nutzers.

## 0.4.3 – 2026-11-07

- **Karten: „Custom element not found“ behoben.** Vor Home Assistant 2026.11 konnte die Kartenauswahl bei manchen Nutzern nur Ladekreise zeigen, obwohl die Kartendatei geladen war: Das Frontend registrierte Karten, die eine Integration per Zusatzmodul mitbringt, manchmal im falschen Register (Frontend-PR #54444, in HA 2026.11 behoben). Außerdem fehlten die Karten auf Seiten, die während des HA-Starts geöffnet wurden (vor allem Companion-App). Wärmewacht trägt die Karten jetzt selbst als **Dashboard-Ressource** ein, hält die Version aktuell und entfernt sie mit dem letzten Eintrag wieder – wie Streckenwacht seit 0.7.1. Bei Ressourcen im YAML-Modus bleibt es beim Zusatzmodul. Anlass: zwei Rückmeldungen aus dem simon42-Forum.
- **Wärme je Gradtag: Vergleich mit dem Vorjahr bis heute.** Der Sensor „Wärme je Gradtag Saison“ verglich die laufende Saison bisher nur mit der *ganzen* Vorsaison. Die enthält aber auch die dunklen Wintermonate, die je Gradtag mehr Wärme brauchen; im Herbst sah das Haus dadurch besser aus, als es ist. Neu sind die Attribute `previous_same_period` (Vorsaison bis zum selben Tag des Vorjahrs), `previous_same_period_until` und `change_percent`, und die Karte „Kennlinie und Heizlast“ zeigt in der Kachel „Vorjahr bis heute 2,31 (−7 %)“. So sieht man witterungsbereinigt, ob das Haus diese Saison mehr oder weniger braucht, etwa nach einer geänderten Heizkurve. Ohne Vorjahresdaten bleibt es bei der Vorsaison.
- **Einrichtung: Kompressorstarts auch aus einem Zähler-Helfer.** Das Feld „Kompressorstarts gesamt“ bietet jetzt auch Helfer vom Typ *Zähler* (`counter.…`) an, nicht nur Sensoren. Ein solcher Helfer hat keine Langzeitstatistik; „Starts Saison“ beginnt dann mit dem ersten gesehenen Stand. Anlass: Rückmeldung aus dem simon42-Forum.

## 0.4.2 – 2026-11-07

- **Hybridanlage: Kessel beim Neu konfigurieren vorbelegt.** Der Abschnitt „Kessel (Hybridanlage)“ stand beim *Neu konfigurieren* immer leer da, obwohl die Zähler gespeichert waren (das Frontend ließ seinen leeren Standardwert vor der Vorbelegung gelten); wer dann OK drückte, verlor die Kessel-Zähler. Auch die Funde der Vorlage für den Kessel erschienen bei der Einrichtung nicht. Jetzt ist der Abschnitt vorbelegt wie die anderen. Wer schon einmal OK gedrückt hat: Kessel-Zähler unter *Neu konfigurieren* wieder eintragen. Anlass: Rückmeldung aus dem simon42-Forum.

- **Hybridanlage ohne Heizstab: keine Heizstab-Prüfungen in der Karte.** Bei vielen Hybridanlagen taut der Kessel ab, und der Heizstab-Zähler bleibt immer bei 0; die Gesundheitskarte zeigte trotzdem „Heizstab bei milder Witterung“ und „Heizstab bei Warmwasser“ mit „In Ordnung“. Sie lässt beide jetzt weg, solange der Heizstab seit der Einrichtung (samt Rückblick) nichts gezählt hat; zählt er einmal, erscheinen sie von selbst. Dafür tragen die beiden Prüfungen das Attribut `aux_used`. Reine Wärmepumpen: unverändert. Anlass: Rückmeldung aus dem simon42-Forum.
- **Hybridanlage (EMS-ESP mit langen Namen): Vorlauf und Rücklauf.** Die Vorlage „EMS-ESP Heatpump (HM200, HP Module)“ kannte für Vor- und Rücklauf nur die kurzen MQTT-Namen (`curflowtemp`, `rettemp`). Bei EMS-ESP mit langen Namen (`…heatpump_current_flow_temperature`, `…heatpump_return_temperature`) blieben beide leer und damit Spreizung und Vorlauf je Tag. Bestehende Einträge: unter *Neu konfigurieren* nachtragen. Geprüft an der Diagnose einer echten Anlage (Logano GB125 + HM200.2, Dank an den Nutzer aus dem simon42-Forum).
- **Hybridanlage: Wärme Warmwasser auch aus „el. Erzeugung“.** Ist `…heatpump_dhw_energy` deaktiviert, nimmt die Vorlage jetzt `…heatpump_dhw_el_generation`; an der echten Anlage zeigen beide dieselbe Wärme (auch beim Heizen). Bestehende Einträge: unter *Neu konfigurieren* bei „Erzeugte Wärme Warmwasser“ eintragen.
- **Einrichtung: ein Zähler nur in einem Feld.** Steht derselbe Zähler in zwei Feldern, etwa der Warmwasser-Stromzähler auch als Warmwasser-Wärme, meldet die Einrichtung das jetzt, statt eine Arbeitszahl von 1,0 zu rechnen.
- **Einrichtung, Kessel der Hybridanlage:** Die Hilfetexte nennen neben den MQTT-Namen von EMS-ESP (`boiler_nrgheat2`, `boiler_dhw_nrg2`, …) auch die Namen, unter denen die Sensoren in Home Assistant meist stehen (`…boiler_energy_heating_2`, `…boiler_dhw_energy_2`, `…boiler_gas_meter_heating`, `…boiler_dhw_gas_meter`).
- **Bericht für Fehlermeldung lesbarer:** Einstellungen ohne Python-Schreibweise – `yes`/`no` statt `True`/`False`, `none` statt `None`, Listen ohne Klammern, Zeitpunkte als `2026-11-07 12:39 UTC`. Auch „beta template“, „day values“ und „previous day“.
- **Vorbereitet auf Home Assistant 2027.10:** Die Karte „Jetzt“ liest das Gerät über `config_entry_id` statt des seit 2026.11 abgekündigten `config_entries` (HA schrieb dazu eine Warnung ins Protokoll).

## 0.4.1 – 2026-11-07

- **Neu: Karte „Wärmewacht Gas- und Ölheizung“** (`custom:waermewacht-boiler-card`) für den Eintrag einer Gas- oder Ölheizung vor dem Umstieg: Energiesignatur als Diagramm (auch die vorläufige Gerade), Heizlast je Kelvin und nach Norm, Heizgrenze, Wärme je Gradtag, Vorlauf, Warmwasseranteil, Verbrauch (bei Öl mit Litern) und Kosten der letzten 365 Tage. Fehlt ein Wert, steht der Grund in der Kachel; bei der Heizlast auch, was den Daten noch fehlt (etwa „2 von 8 Wochen · 0 von 5 Frosttagen“). Die Sammelkarte `custom:waermewacht-card` zeigt sie, wenn ein Gas- oder Öl-Gerät gewählt ist. Anlass: Rückmeldung aus dem simon42-Forum.
- **Karten: Geräteauswahl passt zur Karte.** Bisher bot der Editor jeder Karte auch das Gerät einer Gasheizung an, und die Karte meldete dann „Kein Wärmewacht-Gerät gefunden“. Jetzt stehen nur passende Geräte zur Wahl; ist trotzdem das falsche gewählt (etwa per YAML), nennt die Karte die passende. Die Energiesignatur der Wärmepumpe beschriftet eine vorläufige Gerade jetzt als „Gerade (vorläufig)“.
- **README, Karten:** Was zu tun ist, wenn die Karten in der Suche nicht auftauchen (Neustart, Eintrag einrichten, Seite neu laden bzw. Frontend-Cache der App zurücksetzen), dazu ein Test über die Adresse der Kartendatei. Anlass: zwei Rückmeldungen aus dem simon42-Forum.
- **Lambda nicht mehr Beta, dazu der Volumenstrom.** Die Vorlage ordnet jetzt auch den Volumenstrom der Wärmesenke zu (`volume_flow_heat_sink`, L/h), den bisher nur die manuelle Zuordnung kannte; damit gibt es die Durchfluss-Prüfung ohne Handarbeit. Bestehende Lambda-Einträge ohne Volumenstrom übernehmen ihn beim nächsten Start selbst. Geprüft am Bericht einer echten EU13L (lambda_heat_pumps 3.6.1): Alle Zuordnungen stimmen, die Arbeitszahl passt zu der der Lambda (Dank an den Nutzer aus dem simon42-Forum). In der Einrichtung steht sie deshalb jetzt ohne „(beta)“.

## 0.4.0 – 2026-11-07

- **Neu: Ölheizung vor dem Umstieg.** In der Einrichtung gibt es neben der Gasheizung jetzt **Ölheizung (vor dem Umstieg)**: Heizlast, Heizgrenze, Warmwasseranteil und Vorlauf wie beim Gas, aus einem Zähler in kWh oder Litern oder von Hand abgelesen – Ölzähler oder **Tankstand mit Nachfüllen** (eigene Entität „Nachfüllen eintragen“ und Aktion „Öl-Nachfüllung eintragen“). Ein Stand bis 100 Liter über dem erwarteten (ungenau abgelesen) wird angenommen und mit dem nächsten Rückgang verrechnet; liegt er mehr darüber, fehlt meist eine Nachfüllung. Ein Liter sind 10,66 kWh auf den Brennwert (einstellbar). Den Nutzungsgrad wählst du über die **Kesselart** (Brennwert 0,87, Niedertemperatur 0,79, Konstanttemperatur 0,70) oder trägst einen eigenen ein; den Preis in € je 100 Liter. Die Sensoren heißen „Heizöl 365 Tage“ und „Ölkosten 365 Tage“.
- Die Aktionen zum Zählerstand heißen jetzt „Zählerstand eintragen (Gas, Öl)“ und „Zählerstand löschen (Gas, Öl)“; die Aktions-IDs bleiben (`add_gas_reading`, `remove_gas_reading`).
- **Demo mit den echten Karten:** Die [Demo](https://waermewacht.github.io/integration/) zeigt jetzt die Karten von Wärmewacht selbst (mit erfundenen Daten), ein Klick auf einen Wert öffnet seine Attribute wie in Home Assistant. Neu ist eine Hybridanlage im Januar, bei der unter −3 °C der Kessel heizt.

## 0.3.2 – 2026-11-06

- **Karten in Abschnitten richtig breit:** Kosten, Takte, Gesundheit und Co. füllten im Abschnitts-Dashboard nur die halbe Breite ihres Abschnitts. Jetzt nutzen alle Karten die ganze Breite; die Arbeitszahlen-Tabelle passt auch in eine schmale Spalte.
- **Gerätename nur, wo nötig:** Die Karten zeigen den Namen der Wärmepumpe nur noch, wenn mehrere Wärmepumpen da sind und keine gewählt ist (oder mit `show_device: true`).
- **Gesundheit: Heizstab beim Abtauen** steht jetzt mit in der Zeile („· beim Abtauen … kWh“), wenn es ihn gab.

## 0.3.1 – 2026-11-06

- **Neu: eigene Karten fürs Dashboard.** Wärmewacht bringt neun Karten mit, eine je Thema: Jetzt, Arbeitszahlen, Gesundheit, Takte, Warmwasser, Kosten, Hybridanlage, Kennlinie und Heizlast sowie Wärme und Strom je Monat. Sie stehen in der Kartenauswahl unter „Wärmewacht“, ohne Zusatzkarten aus HACS und ohne Ressource eintragen. Die Karten finden ihre Entitäten selbst, auch bei anderer Sprache oder umbenannten Entity-IDs, und zeigen Zahlen und Befunde so, wie Home Assistant sie formatiert. Kennlinie, Energiesignatur und Monatssäulen sind eigene Diagramme (kein apexcharts nötig). Für alles in einer Karte gibt es zusätzlich „Wärmewacht“.

## 0.3.0 – 2026-11-06

- **Daikin Altherma über P1P2MQTT nicht mehr Beta:** Die Vorlage läuft seit Ende Oktober an zwei echten Altherma 3 und passt zu deren eigenen Zählern; in der Einrichtung steht sie jetzt ohne „(beta)“.
- **Neu (Beta): Hybridanlagen aus Wärmepumpe und Öl- oder Gaskessel.** Mit einem Kessel neben der Wärmepumpe (neuer Abschnitt „Kessel (Hybridanlage)“ in der Einrichtung) zählt Wärmewacht die Wärme beider: Heizlast, Energiesignatur und Wärme je Gradtag beschreiben jetzt das ganze Haus, nicht nur den Teil, den die Wärmepumpe liefert. Neu sind „Anteil Wärmepumpe Heizen“ (Monat, Saison) sowie Wärme und Brennstoff des Kessels als eigene Sensoren. Die Arbeitszahlen bleiben die der Wärmepumpe; der Kessel zählt dort nie mit. Als Kesselwärme nimmt Wärmewacht, was der Kessel selbst meldet, sonst Brennstoff × Kesselnutzungsgrad (einstellbar, Vorgabe 0,87).
  - **Vorlage „EMS-ESP Heatpump“:** Bei einem Hybrid Manager HM200 legt EMS-ESP die Wärmepumpe als eigenes Gerät „Heatpump“ an, das Gerät „Boiler“ ist dort der Kessel. Wärmewacht fand deshalb keine Wärmepumpe und bot nur die manuelle Zuordnung an. Die neue Vorlage findet Wärmepumpe, Kessel, Außen- und Speichertemperatur selbst.
  - Grundlage sind die MQTT-Daten einer echten Hybridanlage (Dank an den Nutzer aus dem simon42-Forum) und der EMS-ESP-Quellcode. Die Werte des Kessels sind Schätzungen des Kessels selbst; der Anteil der Wärmepumpe ist eine gute Größenordnung, kein Messwert.
- **Neu: Befund jeder Prüfung in Worten.** Zu jeder Prüfung des Gesundheits-Checks (auch zum Takten) gibt es einen Sensor „Befund …“: „In Ordnung“, „Auffällig“ oder der Grund, warum es noch kein Urteil gibt (etwa „Noch keine Vorsaison“), übersetzt in die Sprache von Home Assistant. Karten brauchen dafür keine eigene Übersetzungstabelle mehr; in Vorlagen liefert `state_translated()` den Text. Die Binärsensoren bleiben für Automationen und tragen weiter die Zahlen.
- **README: zwei neue Dashboard-Beispiele** ohne Zusatzkarten aus HACS: alle Arbeitszahlen als Tabelle (Heizen, Warmwasser, beides, Kühlen × heute, Monat, Saison, gesamt) und der Gesundheits-Check auf einen Blick (je Prüfung grün, rot oder grau, der Grund in Worten und die entscheidende Zahl). Die Demo zeigt beides genauso.
- **Heizstab beim Abtauen getrennt.** Manche Wärmepumpen schalten den Heizstab während einer Abtauung zu, und Bosch bucht ihn dann auf den Warmwasser-Heizstabzähler, wenn gerade Warmwasser geladen wird. „Heizstab bei Warmwasserladungen“ zählte das bisher als Heizstab fürs Warmwasser, obwohl die Ladung ihn nicht brauchte. Jetzt rechnen diese Prüfung und „Heizstab bei milder Witterung“ den Heizstab während einer Abtauung (und bis 2 Minuten danach, weil Zähler etwas verspätet melden) heraus und zeigen ihn getrennt: `aux_kwh_defrost` und `defrost_aux_charges` bzw. `aux_kwh_defrost_7d`, an „AZ Warmwasser letzte Ladung“ ebenfalls `aux_kwh_defrost`. **`aux_kwh` und `aux_share` enthalten den Abtau-Teil nicht mehr**; wer sie in einem eigenen Dashboard zeigt, sieht dort jetzt weniger. Die Arbeitszahlen bleiben gleich, der Heizstab beim Abtauen gehört weiter zum Strom. Das geht nur mit laufenden Zählern in 0,01 kWh (z. B. EMS-ESP ab 3.9) und mit einer Betriebsart, die Abtauen meldet, und nur ab dem Update, nicht rückwirkend.
- **Neu: Schaltfläche „Bericht für Fehlermeldung“** am Gerät (unter *Diagnose*), auch für die Gasheizung. Sie zeigt einen kurzen Bericht als Benachrichtigung zum Kopieren in ein Issue: Versionen, die Zuordnung nach Rolle (Integration, Einheit, Zustandsklasse, Zustand), Einstellungen, unbekannte Sensoren mit Grund und offene Reparaturhinweise – ohne Entity-IDs, Namen und Bereiche. Viele wollen die Diagnose-Datei nicht öffentlich teilen, weil Home Assistant ihr unter anderem die Liste aller installierten Integrationen voranstellt (Rückmeldung in [#3](https://github.com/waermewacht/integration/issues/3)). Die README erklärt jetzt unter „Fehler melden“, was in der Diagnose-Datei steht und welche Teile man vor dem Teilen löschen darf.
- **README, Gasheizung:** Abschnitt „Später ändern“: Zähler, Außentemperatur und Vorlauf lassen sich unter *Neu konfigurieren* tauschen, Löschen und Neuanlegen ist nie nötig. Dasselbe steht jetzt deutlicher unter „Neu konfigurieren“ (Rückmeldung in [#3](https://github.com/waermewacht/integration/issues/3): Eintrag gelöscht, weil das nicht klar war).
- **README, Grenzen der Gasheizung:** Solarthermie genauer: Sie senkt den Warmwasseranteil, und je nachdem, wann sie liefert, wird die Gerade steiler oder flacher. Bisher stand dort pauschal „Heizlast zu niedrig“.
- **Gasheizung ein zweites Mal eingerichtet: klarer Hinweis.** Wer für einen schon eingerichteten Gaszähler einen weiteren Eintrag anlegte, bekam „Diese Wärmepumpe ist bereits eingerichtet“ und dachte, das Speichern habe nicht geklappt. Jetzt nennt der Hinweis den bestehenden Eintrag und wo sich Felder nachtragen lassen: Entitäten wie Vorlauftemperatur oder Warmwasser-Zähler unter ⋮ → Neu konfigurieren, Normaußentemperatur und Preise unter dem Zahnrad. Auch bei der Wärmepumpe verweist der Hinweis jetzt auf „Neu konfigurieren“ ([#3](https://github.com/waermewacht/integration/issues/3)).
- **Einstellungen (Zahnrad) verweisen auf „Neu konfigurieren“.** Wer eine Entität ändern wollte, suchte sie unter dem Zahnrad, wo nur Kennwerte und Preise stehen. Oben im Formular steht jetzt, dass Zähler und Sensoren beim Eintrag unter ⋮ → Neu konfigurieren getauscht, ergänzt oder entfernt werden, bei Wärmepumpe und Gasheizung ([#3](https://github.com/waermewacht/integration/issues/3)).

## 0.2.7 – 2026-11-05

- **Neue Signale auch von Quellen, die nach Wärmewacht starten.** Wärmewacht übernimmt Signale, die eine Vorlage später gelernt hat (etwa den Kompressorstatus von Bosch HomeCom ab 1.6.1), beim Start des Eintrags. Nach einem Neustart von Home Assistant war Bosch HomeCom zu diesem Zeitpunkt aber oft noch nicht so weit, weil es auf die Cloud wartet. Wärmewacht fand dann nichts, und beim nächsten Neustart passierte dasselbe: Der Kompressorstatus und damit Abtauungen und die Betriebsart je Lauf kamen nie an, auch nicht mit 0.2.6. Jetzt versucht Wärmewacht es noch einmal, wenn Home Assistant fertig gestartet ist, und zehn Minuten später für Quellen, die noch länger brauchen (z. B. über MQTT).
- **Eigene Sensoren sind keine Quelle mehr.** Beim Einrichten und unter „Neu konfigurieren“ ließen sich Sensoren von Wärmewacht selbst als Quelle wählen, etwa der eigene „Strom Standby“ als Standby-Zähler. Der Eintrag las dann seine eigenen Ergebnisse. Das Formular lehnt solche Sensoren jetzt mit einem Hinweis ab (Rückmeldung mit Diagnose zu einer Viessmann Vitocal 151-A). Bestehende Einträge mit einem eigenen Sensor lesen ihn nicht mehr, und ein Reparaturhinweis bittet, ihn unter „Neu konfigurieren“ zu entfernen. Was schon damit gebucht wurde, bleibt. Bei der Gasheizung lässt sich die Außentemperatur nicht weglassen; dort steht nur eine Warnung im Protokoll.
- **Übersichtlicheres Formular mit Vorlage.** Die Abschnitte zeigen nur noch die Felder, die die Vorlage gefunden hat, bei einer ViCare-Anlage etwa 10 statt rund 30. Alle übrigen stehen eingeklappt unter „Weitere Felder (von der Vorlage nicht gefunden)“, mit dem Hinweis, sie nur auszufüllen, wenn die Entität genau das liefert. Eine ähnlich klingende Entität (etwa Frostschutz statt Abtauen) ergibt falsche Werte. Das gilt auch unter „Neu konfigurieren“; bei eigener Zuordnung bleibt das Formular, wie es war. Der Text oben nennt außerdem die Einrichtung nur mit Kompressor (Takte und Strom ohne Arbeitszahlen). Anlass: Rückmeldung eines Viessmann-Nutzers.
- **ViCare E3: Vorlage trägt die Verdichterphase nicht mehr ein.** Bei E3-Reglern (Vitocal 150-A bis 252-A) liefert sie keine Betriebsart. Die Vorlage ließ sie bisher nur weg, wenn sie beim Einrichten gerade `ready` oder `not_ready` zeigte. Stand der Verdichter still („off“), kam sie ins Formular, und kurz darauf bat ein Hinweis, sie wieder zu entfernen. Jetzt erkennt die Vorlage E3 an den Stromzählern, die nur E3-Regler liefern. Bestehende Einträge: unter *Neu konfigurieren* das Feld „Betriebsart (Aktivität)“ leeren, dann verschwindet der Hinweis.
- **ViCare: Tageswechsel geklärt.** Bei einer Vitocal 151-A beginnen die Tageswerte der Cloud um Mitternacht Ortszeit, nicht um Mitternacht UTC. Wärmewacht zählt weiter in UTC-Tagen, weil das beide Fälle verträgt: Der Verbrauch der ersten Stunde nach Mitternacht (im Sommer der ersten zwei) kommt etwas später an, aber vollständig. Ein Test rechnet das für Winter und Sommer nach; README und Doku sind angepasst.
- **Diagnose: Messwerte bleiben lesbar.** Damit keine Seriennummern in der Datei landen, ersetzt Wärmewacht lange Zahlen durch erfundene. Das traf bisher auch die Zustände der Quell-Entitäten: Zählerstände ab 1000 und die Jahreszahl in Zeitstempeln kamen verfälscht an. Jetzt bleiben Zahlen von Entitäten mit Einheit oder Zustandsklasse sowie Datums- und Zeitangaben, wie sie sind. Zahlen ohne Einheit und andere Texte werden weiter verfremdet.
- **„Effizienz gesunken“ bei oft taktenden Anlagen:** Vor der Einrichtung rechnet Wärmewacht aus den Stundenwerten der Zähler und erkennt Stillstand nur in Stunden ganz ohne Wärme. Bei einer Anlage, die alle paar Minuten startet, zählte der Stillstand dort fast vollständig als Lauf: Die Vorsaison wirkte schlechter, als sie war, und ein echter Effizienzverlust in der laufenden Saison konnte unentdeckt bleiben (simuliert: 20 % Verlust erschienen als 9 %). Reichen die beiden verglichenen Zeiträume über die Einrichtung, vergleicht Wärmewacht sie jetzt beide nach derselben Methode aus den Zählern. Die angezeigten AZ-Kennlinien bleiben, wie sie sind; die README nennt die Unschärfe vor der Einrichtung jetzt genauer.
- **Demo zum Ausprobieren ohne Installation:** [waermewacht.github.io/integration](https://waermewacht.github.io/integration/) zeigt Arbeitszahlen, Takte, Gesundheits-Check, Warmwasser, AZ-Kennlinie, Energiesignatur und den Bericht – für eine kalte Januarwoche, einen milden Herbst mit zu großer, taktender Anlage und eine Gasheizung vor dem Umstieg. Alle Werte sind erfunden und so gekennzeichnet; gerechnet werden sie vom Code der Integration.
- Kategorien im Manifest für die neue Integrationsübersicht von Home Assistant 2026.11.
- README: Hinweis „Neu“ auf die Angabe zu den Vorlagen gekürzt.
- Intern: `tools/make_demo.py` erzeugt die Daten der Demo, der Workflow „Demo“ veröffentlicht sie über GitHub Pages.
- **Kein Energieverlust mehr, wenn eine Quelle nach einem Aussetzer nachholt.** Manche Quellen (beobachtet bei Daikin über P1P2MQTT) melden nach einem kurzen Ausfall erst ihren alten Zählerstand und Sekunden später 2–3 kWh auf einmal: die Energie der Minuten, in denen der Zähler stand. Wärmewacht hielt das für einen unplausiblen Sprung und buchte es nicht, weil es die Zeit nur ab dem letzten gemeldeten Wert rechnete. Jetzt zählt die Zeit ab dem letzten Anstieg des Zählers, höchstens eine Stunde zurück. Grobe Ausreißer werden weiter abgewiesen. Mit dem Verlauf aus dem Forum nachgerechnet: vorher 5 kWh Wärme verloren, jetzt keine.
- **Diagnose: Zählersprünge mit Werten.** Steigt ein Energiezähler schneller, als eine Wärmepumpe liefern kann, bucht Wärmewacht den Anstieg nicht und zählte bisher nur das Ereignis. Die Diagnose nennt jetzt für die letzten fünf Sprünge Zähler, Zeitpunkt, alten und neuen Wert und den Abstand zum vorigen Wert in Sekunden. Daran lässt sich erkennen, ob die Quelle einen Ausreißer hatte oder nach einer Pause mehrere kWh auf einmal nachgeholt hat (Anlass: Rückmeldung im simon42-Forum, 5 kWh Wärme bei ganzzahligem Zähler nicht gebucht).

## 0.2.6 – 2026-11-02

- **ViCare: kein Plattenzugriff beim Start.** Die Vorlage für ViCare nennt ihre Zeitzone für die Tageswerte (UTC) jetzt als festen Wert statt als Namen. Bisher schlug Wärmewacht den Namen beim Einrichten nach; war die Zone noch nicht geladen, las Home Assistant dafür eine Datei und hielt solange alles andere an (Hinweis aus der HACS-Prüfung).
- **README: Installation über die HACS-Suche** an erster Stelle, das benutzerdefinierte Repository nur noch als Rückfall.
- **Bosch HomeCom: Betriebsart wird jetzt übernommen.** `bosch_homecom` 1.6.1 liefert den Sensor „Kompressorstatus“ und damit Abtauungen, Spreizung und mittleren Vorlauf. Bestehende Einträge haben ihn bisher nicht übernommen: Wärmewacht hatte ihn schon als bekannt abgehakt, als es ihn noch gar nicht gab. Jetzt gilt ein Signal erst als bekannt, wenn es eine Entität dafür gab, und Einträge von 0.2.5 und älter übernehmen den Kompressorstatus beim nächsten Start. Ebenso wird ein Signal nicht mehr abgehakt, wenn die Quelle beim Start von Home Assistant noch nicht bereit war.
- **EMS-ESP: Heizstab je Betriebsart auf 0,01 kWh.** Ab EMS-ESP 3.9 (bisher Entwicklerversion) gibt es den Heizstab-Strom für Heizen und Warmwasser auch mit Nachkommastellen (`metereheatheat`, `dhw_metereheat`). Die Vorlage nimmt diese Zähler zuerst; bestehende Einträge wechseln beim nächsten Start von selbst, die ganzzahligen Zähler liefern weiter den Rückblick für die Zeit davor. Kleine Mengen (Legionellenschaltung) und die Warmwasser-Werte je Ladung werden damit genauer.
- **Gasheizung ohne Zähler in Home Assistant: Ablesung von Hand.** Bei der Einrichtung „Ablesung von Hand“ wählen und den Stand des Gaszählers ab und zu eintragen – über die neue Entität „Zählerstand eintragen“ oder die Aktion „Gas-Zählerstand eintragen“, die auch ältere Stände aus Rechnungen nimmt. Jeder Zeitraum zwischen zwei Ablesungen (5 bis 35 Tage) wird ein Punkt der Energiesignatur; daraus kommen Heizlast, Heizgrenze, Wärme je Gradtag, Warmwasseranteil (aus Sommer-Zeiträumen) und der Verbrauch der letzten 365 Tage. Am besten wöchentlich ablesen.
- **Gasheizung: Vorlauf bei 0 °C und bei Normaußentemperatur.** Neues optionales Feld „Vorlauftemperatur“ (Therme oder Heizkreis, mit Langzeitstatistik). Wärmewacht legt wie bei der Wärmepumpe eine Gerade durch den Vorlauf an Heiztagen und zeigt ihn bei 0 °C und – mit eingestellter Normaußentemperatur – am kältesten Auslegungstag. Damit lässt sich vor dem Umstieg abschätzen, welchen Vorlauf eine Wärmepumpe höchstens liefern müsste. Weil Warmwasserladungen den Vorlauf der Therme heben, gibt es den Wert nur mit eigenem Warmwasser-Zähler oder mit „Gas nur Heizen“ ohne Warmwasser.
- **Rückblick für neue Zähler von selbst:** Kommt ein Energiezähler unter „Neu konfigurieren“ dazu oder wechselt Wärmewacht auf den genaueren Zähler (EMS-ESP oben), rechnet es die Zeit vor der Einrichtung beim nächsten Start selbst aus der Langzeitstatistik nach. Bisher brauchte es dafür die Schaltfläche „Rückblick neu berechnen“; sie bleibt für nachträglich importierte Statistik.
- **Neuer Zähler, neuer Anfang:** Wechselt die Entität eines Zählers (Neu konfigurieren oder der Wechsel oben), beginnt Wärmewacht beim neuen Zähler mit dessen erstem Wert, statt die Differenz zum letzten Wert des alten Zählers zu buchen.

## 0.2.5 – 2026-11-02

- **Kennzahlen als eigene Sensoren:** „Heizstab-Anteil Heizen“ und „Heizstab-Anteil Warmwasser“ (je Monat und Saison), „Heizgrenze“ und „Stillstand-Leistung 7 Tage“. Bisher standen diese Werte nur in Attributen, die Home Assistant erst unter ⋮ → Details zeigt (Rückmeldung im simon42-Forum). Die Attribute bleiben zusätzlich erhalten.
- **Läufe bei teilweisem Quellenausfall:** Fällt während eines Laufs ein Energiezähler oder ein Signal der Betriebsart länger als 5 Minuten aus, gilt der Lauf jetzt als unsicher und zählt nicht mehr für Laufzeit je Start, Kurzläufe und Pausen. Anlass: Bei einem Ausfall der Bosch-Cloud blieb der lokale Kompressorwert 17 Stunden eingefroren, und Wärmewacht sah einen einzigen Lauf statt drei. Ein Ausfall, der schon vor dem Lauf begann, zählt nicht, damit ein länger fehlender Zähler nicht jeden Lauf unsicher macht.

## 0.2.4 – 2026-11-01

- **Vorläufige Heizlast-Gerade:** Reichen die Wochen für die Energiesignatur, fehlen aber kalte Wochen (zu wenig Spanne oder keine Frosttage), zeigen die Attribute von „Heizlast je Kelvin“ die Gerade jetzt schon als vorläufig (`preliminary: true`): Steigung, Achsenabschnitt, Heizgrenze und R². Bisher war dann alles leer, obwohl die Wochen schon viel sagten. Der Zustand bleibt unbekannt, und die Heizlast bei Normaußentemperatur fehlt weiter, weil sie aus milden Wochen weit hochgerechnet wäre. Gilt für Wärmepumpe und Gasheizung, die Diagramm-Karte zeichnet die vorläufige Gerade schon (Rückmeldung im simon42-Forum: Gaszähler erst seit Ende Januar aufgezeichnet).

## 0.2.3 – 2026-10-31

- **Heizstab-Anteil je Betriebsart:** Die Sensoren „Heizstab-Anteil Monat“ und „Saison“ haben jetzt die Attribute `heating` und `dhw` mit dem Anteil innerhalb von Heizen bzw. Warmwasser. Der Gesamtwert wirft beides zusammen; hilft der Heizstab nur beim Warmwasser, sah das bisher nach Heizstab im Heizbetrieb aus (Rückmeldung im simon42-Forum).
- **Tagebuch: Laufzeit je Betriebsart über Mitternacht:** Ein Lauf über Mitternacht zählte bisher mit seiner ganzen Zeit zu dem Tag, an dem er endete, ein Tag ganz ohne Laufende gar nicht. Bei langen Läufen kam ein Tag so auf mehr als 24 Stunden. Jetzt zählt jeder Lauf anteilig zu den Tagen, die er berührt, wie schon die Laufzeit. Bisher wertet nichts diese Zahlen aus; sie stehen im Tagebuch und in der Diagnose.
- **Gesamtzähler im Platz eines Tageswerts:** Bei Quellen mit Tageswerten (Bosch HomeCom, ViCare, MELCloud und weitere) zählte Wärmewacht einen von Hand eingetauschten Gesamtzähler mit seinem ganzen Wert oder gar nicht, ohne Hinweis. Die Einrichtung warnt jetzt, wenn ein gewählter Zähler an mehreren Tagen steigt, ohne neu zu beginnen (unverändert noch einmal absenden übernimmt ihn), und bestehende Einträge bekommen einmal am Tag geprüft den Reparaturhinweis „Gesamtzähler statt Tageswert“.
- **Sauberes Entladen:** Beim Neuladen oder Löschen eines Eintrags laufen keine Auswertungen der alten Laufzeit mehr weiter. Bisher konnte eine gerade laufende Prüfung danach noch einen Reparaturhinweis setzen, im schlimmsten Fall für einen schon gelöschten Eintrag. Speichern und das einmalige Verschieben der nachgetragenen Statistik laufen noch zu Ende, bevor der letzte Stand geschrieben wird.

## 0.2.2 – 2026-10-30

- **Tageszähler werden erkannt:** Wer bei einer eigenen Zuordnung versehentlich einen Tageszähler („Energie heute“) statt des Gesamtzählers wählt, bekam zu wenig Energie gezählt, an Tagen unter 1 kWh gar keine. Erkannt wird ein solcher Zähler an der Statistik der letzten vier Tage: Er fällt an verschiedenen Tagen zur selben Uhrzeit zurück. Die Einrichtung warnt dann; wer sicher einen Gesamtzähler gewählt hat, sendet unverändert noch einmal ab. Beim Neu konfigurieren werden nur neu gewählte Zähler geprüft. Bestehende Einträge bekommen einmal am Tag geprüft einen Reparaturhinweis „Tageszähler statt Gesamtzähler“, auch ohne Außentemperatur. Vorlagen für Quellen mit Tageswerten (Bosch HomeCom, ViCare, MELCloud) sind nicht betroffen.
- **Reparaturhinweise verschwinden nach dem Neu konfigurieren:** Ein behobener Hinweis blieb bisher stehen, bis Home Assistant neu startete, weil der neu geladene Eintrag ihn nicht kannte. Jetzt prüft der Eintrag nach dem Laden jeden Hinweis neu.
- **Neu konfigurieren mit anderem Zähler:** Bei einer eigenen Zuordnung und bei der Gasheizung zieht die Kennung des Eintrags jetzt mit, wenn man den ersten Zähler wechselt. Bisher prüfte Wärmewacht beim Anlegen einer weiteren Wärmepumpe noch gegen den alten Zähler.
- **HACS ohne Länderangabe:** Wärmewacht hat keinen Landesbezug und erscheint jetzt auch bei HACS-Nutzern, die einen anderen Länderfilter als Deutschland gesetzt haben.
- **Umbenannte Quellen werden nachgezogen:** Ändert sich die Entity-ID einer Quelle (Entitäts-Einstellungen, „Entity-IDs neu erstellen“ am Gerät), übernimmt Wärmewacht die neue ID selbst und lädt den Eintrag einmal neu, auch wenn viele Quellen kurz nacheinander umbenannt werden. Bisher fehlten die Quellen danach („Entität fehlt“), bis man neu konfiguriert hat. Die Urteile zu Vorlauf/Rücklauf und Betriebsart sowie die Saison-Basis der Starts bleiben dabei erhalten. Eine gelöschte Entität bleibt ein Fall für „Neu konfigurieren“.
- **README:** Inhaltsverzeichnis oben (deutsch und englisch) und ein Screenshot zur Gasheizung vor dem Umstieg, aufgenommen als Gegenprobe mit den Wärmezählern einer Wärmepumpe.

## 0.2.1 – 2026-10-30

- **Heizlast ohne Tage mit ausgeschalteter Heizung:** Die Energiesignatur zählt nur noch Tage mit mindestens 1 kWh Heizwärme, wie die Gradtage. Bisher gingen kühle Wochen ein, in denen gar nicht geheizt wurde (Sommerbetrieb von Hand gehalten, Gasheizung im Herbst noch aus). Diese Punkte bei 0 kW machten die Gerade zu steil; an einer Anlage stieg die Heizlast dadurch um 6 %. Gilt für Wärmepumpe und Gasheizung.

## 0.2.0 – 2026-10-30

- **Neu: Gasheizung vor dem Umstieg.** In der Einrichtung gibt es die Quelle „Gasheizung (vor dem Umstieg)“: ein Gaszähler (kWh oder m³) oder der Zähler der Therme, wahlweise mit Warmwasser-Zähler, und die Außentemperatur. Wärmewacht rechnet aus der Langzeitstatistik der letzten 365 Tage die Heizlast (je Kelvin und bei Normaußentemperatur), die Heizgrenze, die Wärme je Gradtag, den Warmwasseranteil sowie Gas und Gaskosten. Ohne eigenen Warmwasser-Zähler schätzt es das Warmwasser aus dem Verbrauch an warmen Tagen (Sommersockel). Ein Gaszähler mit langer Statistik liefert die Werte sofort. Die Aktion „Heizlast“ geht auch für Gas-Einträge.
- **Betriebsart aus Merkern:** Läuft der Kompressor und kein Merker (Abtauen, Warmwasser, Kühlen, Heizen) ist an, zählt der Lauf jetzt als Heizen statt als „aus“. Bisher fielen solche Läufe aus Spreizung, Vorlauf und Laufzeit je Betriebsart heraus. Betrifft Waterkotte, Daikin (P1P2MQTT), Stiebel und manuell zugeordnete Merker.
- **Neuer Problem-Sensor „Warmwasser-Effizienz unter Vorjahr“:** vergleicht die AZ normaler Warmwasser-Ladungen der letzten 30 Tage mit denselben 30 Tagen des Vorjahres und meldet einen Rückgang ab 15 % (z. B. höhere Speichertemperatur, verkalkter Wärmetauscher). Grundlage ist das Tagebuch, das die Ladungen seit 0.1.0b8 festhält; der Sensor bleibt deshalb bis etwa Ende Oktober 2027 unbekannt (`no_previous_year`). Braucht Ladungen und die Warmwasser-Temperatur.
- **Waterkotte:** Die Vorlage nimmt die Heizfreigabe (`status_heating`) nicht mehr als Merker „Heizen“. Sie steht auch bei stehendem Kompressor auf „an“; Heizen ergibt sich jetzt aus dem Lauf ohne anderen Merker.

## 0.1.6 – 2026-10-29

- **Neue Schaltfläche „Rückblick neu berechnen“:** rechnet die Energie vor der Einrichtung neu aus der Langzeitstatistik, mit den heutigen Entitäten und Regeln. Für Zähler, die erst über „Neu konfigurieren“ dazukamen (bisher fehlte ihre Vergangenheit), und nach Updates, die den Rückblick verbessern – statt den Eintrag neu anzulegen (Rückmeldung im simon42-Forum).
- **Warmwasser je Ladung bei Zählern in ganzen kWh** (Daikin über P1P2MQTT): Die Brücke meldet den Strom einer Ladung bis zu einer halben Stunde nach ihrem Ende. Wärmewacht wartete nur 5 Minuten, die Ladung stand ohne Strom da („AZ Warmwasser letzte Ladung“ unbekannt, „Ladungen 30 Tage“ zu hoch). Bei ganzen kWh wartet es jetzt bis zu 2 Stunden oder bis zur nächsten Ladung (Rückmeldung im simon42-Forum).
- **README:** eedc (Energie Effizienz Data Center) unter „Verwandte Projekte“. Neuer Abschnitt „Recorder schlank halten“: welche Entitäten der Recorder für Wärmewacht aufzeichnen muss, welche er aufzeichnen sollte und welche fehlen dürfen, mit Beispiel für `include` (Rückmeldung im simon42-Forum).

## 0.1.5 – 2026-10-29

- **Arbeitszahl Warmwasser bei Zählern in ganzen kWh** (Daikin über P1P2MQTT): Der Rückblick aus der Statistik buchte einen großen Teil des Warmwasser-Stroms als Stillstand, weil Wärme und Strom eines Laufs in verschiedenen Stunden um eine kWh weiterzählen. Die AZ Warmwasser lag dadurch deutlich zu hoch (an einer Anlage 5,8 statt 3,3). Jetzt zählt Strom solcher Zähler als Lauf, wenn dieselbe Betriebsart bis zu zwei Stunden davor oder danach Wärme geliefert hat. Gilt für Einträge, die neu angelegt werden, und für die Aktion „Bericht“ (Rückmeldung im simon42-Forum).
- **Starts Saison bei Startzählern ohne Statistik:** Hat der Startzähler der Wärmepumpe keine Langzeitstatistik (P1P2MQTT: keine Zustandsklasse), blieb „Starts Saison“ dauerhaft unbekannt. Jetzt zählt der Sensor ab dem ersten gesehenen Stand der Saison (Attribut `since`), auch über Neustarts (Rückmeldung im simon42-Forum).
- **Einrichtung verständlicher:** Felder heißen klarer („Erzeugte Wärme Heizen“, „Warmwasser-Temperatur (Ist, Speicher)“), und unter den schwierigen Feldern steht eine Erläuterung – vor allem bei „Kompressor läuft“: eine An/aus-Entität oder eine Zahl über 0, kein Status-Text. Bei der Außentemperatur ist eine nahe Wetterstation ausdrücklich in Ordnung, wenn der Fühler der Wärmepumpe in der Sonne liegt (Rückmeldungen im simon42-Forum).
- **Bosch HomeCom mit Betriebsart:** Die Vorlage nimmt den neuen Sensor „Kompressorstatus“ von `bosch_homecom` (ab [PR #217](https://github.com/serbanb11/bosch-homecom-hass/pull/217)) als Betriebsart. Damit gibt es auch mit HomeCom Abtauungen, die Zuordnung der Läufe zu Heizen und Warmwasser, Spreizung und mittleren Vorlauf. Bestehende Einträge übernehmen den Sensor beim nächsten Start von selbst, sobald er da ist.

## 0.1.4 – 2026-10-29

- **Neue Vorlage (beta): Daikin Altherma über P1P2MQTT** ([P1P2Serial](https://github.com/Arnold-n/P1P2Serial)): die Zähler der Wärmepumpe je Betriebsart (ganze kWh), Takte und Abtauungen (Rückmeldung im simon42-Forum).
- **Neue Vorlage (beta): Buderus/Bosch über MX300, MX400, K30** ([BassXT/buderus](https://github.com/BassXT/buderus), Bosch-Cloud): Arbeitszahlen je Betriebsart aus Lebenszeit-Zählern, Takte und Abtauungen (Rückmeldung im simon42-Forum).
- **EMS-ESP mit langen Namen:** Die Vorlage erkennt jetzt auch das EMS-ESP-Format „Single instance, long names (v3.4)“, bei dem die Entitäten englische Langnamen tragen (`sensor.boiler_energy_heating` statt `sensor.boiler_nrgheat`). Bisher wurde die Wärmepumpe dann nicht gefunden (Rückmeldung im simon42-Forum).

## 0.1.3 – 2026-10-29

- **Durchfluss** lässt sich jetzt auch wählen, wenn die Entität keine Geräteklasse „Volumenstrom“ hat, aber eine bekannte Einheit (z. B. `L/min` bei P1P2MQTT). Bisher blieb die Auswahl leer (Rückmeldung im simon42-Forum).
- **Heizlast (Energiesignatur):** Tage ohne Energiedaten zählen nicht mehr. Lagen Außentemperaturen weiter zurück als die Statistik der Zähler (z. B. ein später angelegter Zähler), gingen diese Wochen mit 0 kW ein und verdarben die Gerade.
- **Intern:** Vorlagen beschreiben das Format ihrer unique_ids als Muster (`id_format`) statt mit eigenem Code; fünf Sonderklassen entfallen. Am Verhalten ändert sich nichts.

## 0.1.2 – 2026-10-28

- **Leistung je Heizlast** wird wie die Arbeitszahlen als Zahl angezeigt (Dezimalkomma statt „1.56“) und bekommt Langzeitstatistik.
- **Einrichtung:** Der Hinweis auf deaktivierte Entitäten erscheint nur noch, wenn eine Vorlage welche nutzen würde (bisher stand dort „…: –.“).

## 0.1.1 – 2026-10-28

Erste Version ohne Beta-Kennzeichen. Die Vorlagen für EMS-ESP und Bosch HomeCom laufen an einer echten Anlage; alle anderen Vorlagen bleiben beta, bis Rückmeldungen mit Diagnose-Datei sie bestätigen. Änderungen seit 0.1.0b8:

**Neue Hersteller (beta, aus dem Quellcode der Integrationen, noch ohne echte Anlage bestätigt):**

- **Viessmann ViCare** (Core `vicare`): Takte, Laufzeiten, Strom je Betriebsart und Kosten. Keine Arbeitszahl, weil Home Assistant keine Wärme liefert. Abtauen bei Vitotronic-Reglern. Tageswerte in UTC-Tagen. Neuer Reparaturhinweis „Betriebsart-Entität ohne Betriebsart“ (E3-Regler melden nur „ready“ / „not_ready“).
- **Mitsubishi Ecodan über MELCloud** (Core `melcloud`): Arbeitszahlen aus den Tageswerten, ohne Takte. MELCloud meldet die Summen des Vortags; Wärmewacht bucht sie in den Vortag.
- **Vaillant myVAILLANT** (`mypyllant`): Arbeitszahlen Stunde für Stunde aus der Statistik von mypyllant, ohne Takte. Neue Reparaturhinweise „keine neuen Energiewerte“ und „Energie-Entitäten haben ihre Bedeutung geändert“.
- **Mitsubishi Ecodan über die F1p-Brücke** (MQTT, CN105): Arbeitszahlen, Takte und Abtauungen; Energie als Vortageswert.
- **Mitsubishi Ecodan mit ESPHome-Firmware** ([esphome-ecodan-hp](https://github.com/gekkekoe/esphome-ecodan-hp)): wie die F1p-Brücke, ohne Startzähler. Erkannt an den Firmware-Namen der Entitäten in allen 14 Sprachen.
- **Waterkotte** (`waterkotte_heatpump`, EcoTouch): Arbeitszahlen, Takte. Der Kompressorstrom kommt nur als Jahressumme für alle Betriebsarten; Wärmewacht ordnet ihn der laufenden Betriebsart zu (neues Feld „Strom Kompressor gesamt“ im Abschnitt Betrieb).
- **Viessmann Vitocal 200-A** (geteilt in Außengerät und Systemsteuerung): Die ViCare-Vorlage führt beide Geräte zu einer Wärmepumpe zusammen.
- **Lambda und iDM:** Der Strom beim Abtauen zählt jetzt zur laufenden Betriebsart (meist Heizen), bei Lambda auch der eigene Stillstand-Zähler. Bisher fehlte der Abtau-Strom, die AZ Heizen fiel zu gut aus. Dafür gibt es im Abschnitt Betrieb die neuen Felder „Strom Abtauen“ und „Strom Stillstand“.
- Einrichtung auch nur mit Kompressor: dann Takte und Strom ohne Arbeitszahl. Strom ohne Wärmezähler zählt als Laufstrom.

**Gesundheits-Check:**

- **Neue Reparaturhinweise:** „Vor- und Rücklauf vertauscht?“ (Spreizung beim Heizen einen Tag lang unter −1 K), „Durchfluss unplausibel“ (Faktor 10 gegen Wärme und Spreizung), „Durchfluss 0 beim Heizen“ (15 Minuten).
- **Neue Kennwerte:** „Spreizung 7 Tage“ (kalte Tage), „Leistung je Heizlast“ (mit den neuen Einstellungen Heizleistung bei A−7/W35 und kleinste Heizleistung), „Vorlauf bei 0 °C“ (die Heizkurve, mit dem Wert der Vorsaison), „Starts Saison“ mit Starts je Tag.
- **Neue Attribute:** Anstieg des Stillstands (`rising`), Abtauungen der letzten 7 Tage und je Außentemperatur-Klasse gegen die Vorsaison.

**Gradtage, Kosten:**

- **Wärme je Gradtag** zählt nur Heiztage (ab 1 kWh Heizwärme am Tag). Kühle Tage ohne Heizbetrieb drückten den Wert bisher auf ein Drittel, wenn die Heizung erst im Oktober anlief. Ohne Heizwärme ist er unbekannt statt 0.
- **Kosten-Sensoren** nennen im Attribut `period_start`, ab wann Monat bzw. Saison zählen.

**Kleineres:**

- **Laufzeit heute** in Minuten statt Stunden, wie alle anderen Dauern.
- **Weniger Schreibvorgänge:** Stromkosten in 10-Cent-Schritten, Ersparnis ggü. Gaskessel in ganzen Euro (wie angezeigt), Laufzeit heute in 5-Minuten-Schritten. Gemessen vorher: 78 Zustände pro Stunde für 98 Entitäten, ein Viertel aus Kosten und Ersparnis.
- **Diagnose-Datei:** Buchungsart der Vorlage, Zeitpunkt der letzten Zählerwerte, Stand der Stundenbuchung, letzte Tagebuch-Einträge. Die Entity-IDs der Zuordnung sind jetzt ebenfalls maskiert.
- **„Zähler hängt“ bei Vortageswerten** (F1p, ESPHome) erst nach 30 Stunden Laufzeit ohne neuen Wert statt nach 6: Diese Zähler steigen nur einmal am Tag.
- **Vorlagen ohne Wärme- und Stromleistung:** Wärmewacht hat sie nie ausgewertet, und beim Neu-Konfigurieren gingen sie verloren.

**Beim Update beachten:**

- **Neue Felder der Vorlagen** übernimmt Wärmewacht jetzt selbst: Findet die Vorlage für dieselbe Wärmepumpe ein Signal, das es beim Einrichten noch nicht gab (etwa die Warmwasser-Temperatur oder „Strom Abtauen“ bei Lambda und iDM), wird es beim Start eingetragen. Ein Feld, das du später unter *Neu konfigurieren* entfernst, bleibt entfernt.
- „Laufzeit heute“ wechselt von Stunden auf Minuten; der bisherige Verlauf zeigt bis zum Update Stunden.

## 0.1.0b8 – 2026-10-27

- **Diagnose-Datei für neue Hersteller:** listet unter `source` alle Entitäten der Quellgeräte (Plattform, unique_id, Einheit, Zustand) sowie Hersteller, Modell und Firmware. Seriennummern und Eintrags-IDs sind maskiert. Damit lässt sich aus einer manuellen Einrichtung eine Vorlage bauen.
- **Gradtage:** Sensoren „Gradtage Saison“ (G20/15 nach VDI 3807, als Zähler für Statistik-Karten) und „Wärme je Gradtag Saison“ mit dem Wert der Vorsaison. Der Bericht nennt Gradtage und Wärme je Gradtag gesamt und je Monat.
- **Warmwasser je Ladung:** Sensoren „AZ Warmwasser letzte Ladung“ und „AZ Warmwasser-Ladungen 30 Tage“ (normale Ladungen ohne Desinfektion), mit Dauer, Wärme, Temperaturhub und Heizstab-Anteil als Attribute. Nicht für Bosch HomeCom (Tageswerte).
- **Neues Feld Warmwasser-Temperatur** (Vorlagen EMS-ESP, Bosch HomeCom, Stiebel, Luxtronik) und Sensor „Letzte thermische Desinfektion“. Die Schwelle (Vorgabe 60 °C) steht in den Einstellungen. Bestehende Einträge: die Warmwasser-Temperatur einmal unter *Neu konfigurieren* auswählen.
- **Gesundheits-Check:** Problem-Sensor „Heizstab bei Warmwasserladungen“: mehr als 10 % Heizstab-Strom in normalen Ladungen der letzten 30 Tage.
- **Tagebuch:** enthält jetzt die normalen Warmwasser-Ladungen je Tag, als Grundlage für einen späteren Vergleich mit dem Vorjahr.
- **Effizienz gesunken:** Hat eine Saison Außentemperatur-Klassen zusammengefasst (am Saisonanfang üblich), vergleicht Wärmewacht jetzt mit der Summe der Klassen der anderen Saison über denselben Bereich. Statt „mindestens 2 gemeinsame Klassen“ gilt „mindestens 4 K gemeinsamer Bereich“. Der Vergleich ist damit nicht mehr wochenlang unbekannt.

## 0.1.0b7 – 2026-10-27

- **Weitere Hersteller (beta):**
  - Vorlagen für Luxtronik (alpha innotec, Novelan; Strom je Betriebsart erst ab neuerer Firmware), Stiebel Eltron/Tecalor über die ISG, Panasonic Aquarea über HeishaMon (Integration `aquarea`), Lambda und iDM (Navigator 2.0 mit Weboberfläche).
  - Abgeleitet aus dem Quellcode der jeweiligen Integration, noch nicht an einer echten Anlage bestätigt. Die Einrichtung zeigt sie deshalb mit „(beta)“.
  - Rückmeldungen mit Diagnose-Datei sind willkommen.
- **Gesundheits-Check:**
  - Binärsensoren „Effizienz gesunken“ (AZ Heizen bei gleicher Außentemperatur gegenüber der Vorsaison) und „Heizstab bei milder Witterung“. Reichen die Daten nicht, sind sie unbekannt und nennen den Grund. Schwellen in den Einstellungen.
  - Schaltfläche „Effizienzvergleich neu starten“ nach einer gewollten Änderung, etwa einer neuen Heizkurve.
  - Neue Reparaturhinweise: Zähler steht still, Quelle nicht erreichbar, Außentemperatur unbrauchbar.
  - Tagebuch: ein Eintrag je Tag in der Verlaufsdatei, Grundlage für spätere Prüfungen.
- **Betriebsart aus mehreren Entitäten:** Merker für Abtauen, Warmwasser, Kühlen und Heizen sowie die eingestellte Betriebsart, für Wärmepumpen ohne einzelne Betriebsart-Entität. Die Vorlagen Stiebel und HeishaMon nutzen das; damit gibt es dort Abtauungen, Spreizung und Vorlauf.

## 0.1.0b6 – 2026-10-27

- **AZ-Kennlinie Heizen:** Arbeitszahl je 2-K-Klasse der Tagesmitteltemperatur, laufende und vorige Saison getrennt, als Attribute für ein Diagramm (Beispiel mit apexcharts-card im README). Aktion `performance_curve` für beliebige Zeiträume.
- **Heizlast aus der Energiesignatur:** Heizlast je Kelvin und, mit der neuen Einstellung Normaußentemperatur, die Heizlast bei Normaußentemperatur. Aktion `heat_load`.

- **Strom-Grundpreis** als optionale Einstellung für einen eigenen Wärmepumpenzähler: anteilig in Stromkosten, Wärmekosten und Gasvergleich.

## 0.1.0b5 – 2026-10-27

- **Kosten und Gasvergleich:**
  - Neue Einstellungen Strompreis, Gas-Arbeitspreis und Gas-Grundpreis, alle optional.
  - Damit gibt es die Sensoren Stromkosten Monat und Saison, Wärmekosten je kWh Saison und Ersparnis gegenüber einem Gaskessel (Wirkungsgrad 0,87 auf den Brennwert).
- **Statistik vor der Einrichtung:** Der erste importierte Monat zeigte die ganze Vergangenheit als einen negativen Balken, weil Home Assistant die erste Zeile gegen 0 rechnet. Die Summen werden jetzt einmal angehoben und beginnen bei 0. Ein Import aus 0.1.0b4 wird beim Update repariert.

## 0.1.0b4 – 2026-10-27

- **Statistik vor der Einrichtung:** Die Energie-Sensoren bekommen einmalig die Stunden vor der Einrichtung in ihre Statistik (aus der Statistik der Zähler, Stillstand stundenweise geschätzt). Statistik-Karten zeigen damit auch die Monate davor. Bestehende Einträge holen das beim Update einmal nach. Aufgezeichnete Zeilen bleiben unverändert.
- **Kühlsaison = Kalenderjahr:** „EER Kühlen Saison“ zählt jetzt von Januar bis Dezember, nicht mehr ab Juli. Damit bleibt die Kühlperiode von Frühjahr bis Herbst in einer Saison. Beim Update rechnet Wärmewacht das laufende Jahr aus der Statistik nach.
- **HomeCom-Tageswerte robuster:**
  - Ein Wert wird nach einem Neustart mit seinem eigenen Zeitstempel gebucht. Ein Abruf von gestern zählt nicht mehr als heutiger.
  - Die Plausibilitätsprüfung misst einen Tageswert an der Zeit seit Mitternacht. Ein Abruf, der nach einem Neustart zwei Stunden auf einmal bringt, wird nicht mehr verworfen.
  - Ein verworfener Wert verschiebt die Basis nicht.
- **Periodenwechsel:** Strom eines Abrufs kurz vor Mitternacht landet im selben Tag oder Monat wie seine Wärme. Wartender Strom übersteht einen Stromausfall.

## 0.1.0b3 – 2026-10-27

- **Vorlage Bosch HomeCom** (`bosch_homecom`): findet die Wärmepumpe am Gateway und füllt die Entitäten aus. Die Einrichtung nennt Entitäten, die eine Vorlage bräuchte, die aber deaktiviert sind (bei `bosch_homecom` die Energie je Betriebsart). Tageswerte der Cloud beginnen um Mitternacht neu; ein Rücksprung am selben Tag (Zeitumstellung) wird nicht doppelt gebucht. Stillstand ist hier Strom eines Abrufs ohne Wärme.
- **„Kompressor läuft“** darf auch eine Drehzahl oder Modulation sein (läuft bei über 0).
- **Spreizung und Vorlauftemperatur heute** gibt es nur noch mit Betriebsart. Ohne sie mischten sich Warmwasserläufe in den Heizbetrieb.

## 0.1.0b2 – 2026-10-27

- **Anzeige:** Arbeitszahlen erscheinen jetzt als Zahl mit 2 Nachkommastellen (bisher Rohwert mit vielen Stellen) und mit kurzen Namen, die in Listen nicht mehr abgeschnitten werden: „AZ Heizen Monat“, „AZ Warmwasser Saison“, „AZ Heizen+WW gesamt“, „EER Kühlen …“. Bestehende Entity-IDs bleiben. Ihr Verlauf erscheint jetzt auch in der Statistik (als Zeitmittel; die Bilanz liefern die Energie-Sensoren und der Bericht).
- **Takte ab dem ersten Tag:** Bei der Einrichtung – und beim Update von 0.1.0b1 – holt Wärmewacht Läufe und Abtauungen der letzten Tage aus dem Verlauf von Home Assistant nach (so weit der Recorder sie hält, meist 10 Tage). „Starts heute“, „Laufzeit pro Start 7 Tage“ usw. sind damit sofort gefüllt.
- **Weniger Schreiblast (SD-Karten):** Werte werden auf die angezeigte Genauigkeit gerundet (Energie 0,1 kWh, Laufzeit 0,1 h, Temperaturen 0,1 °C), minütlich wandernde Attribute nicht mehr aufgezeichnet, und die Lauf-Historie liegt in einer eigenen Datei, die nur am Ende eines Laufs und um Mitternacht geschrieben wird.

## 0.1.0b1 – 2026-10-27

Erste Beta.

- **Einrichtung mit Vorlage EMS-ESP** (Bosch/Buderus-Wärmepumpen): findet die Wärmepumpe über die Entitäten-Registry, versteht alle ID-Formate von EMS-ESP und die Betriebsart in allen EMS-ESP-Sprachen; jede Entität lässt sich ändern. Andere Wärmepumpen: eigene Zuordnung.
- **Arbeitszahlen** Heizen, Warmwasser, Heizen + Warmwasser und **Leistungszahl Kühlen** für heute, gestern, Monat, Saison und gesamt (heute/gestern standardmäßig aus). Σ Wärme / Σ Strom; unbekannt statt 0 ohne Wärme oder unter dem Mindeststrom; Attribute zu Zählerschritt und Verlässlichkeit.
- **Stillstand getrennt:** Strom bei stehendem Kompressor zählt nicht in die Arbeitszahl je Betriebsart, wohl aber in Heizen + Warmwasser. Wärme- und Strom-Sensoren je Betriebsart und ein Stillstand-Sensor für die Langzeitstatistik.
- **Abtauen netto:** Beim Abtauen ziehen die Wärmezähler die entzogene Wärme ab; Wärmewacht bucht nur die Netto-Wärme.
- **Takte:** Starts heute/gestern/gesamt, Laufzeit heute, Laufzeit pro Start (heute, 7 Tage, Monat), Kurzläufe, kürzeste Pause, Abtauungen und Binärsensor „Auffälliges Takten“. Neustart mitten im Lauf und Wechsel Heizen → Warmwasser ohne Stopp zählen nicht als neuer Start.
- **Diagnose:** Heizstab-Anteil (Monat, Saison), Spreizung und Vorlauftemperatur im Heizbetrieb.
- **Rückblick:** Bei der Einrichtung füllen die Stundenwerte der Langzeitstatistik heute, gestern, Monat, Saison und gesamt; Stillstand stundenweise geschätzt. Ältere EMS-ESP-Namen desselben Zählers werden mitgelesen. Ein geänderter Saisonbeginn rechnet die Saison neu.
- **Aktion „Bericht“** (`waermewacht.report`): Wärme, Strom und Arbeitszahlen eines beliebigen Zeitraums, mit Monaten – auch vor der Einrichtung.
- **Reparaturhinweise** bei fehlender Entität oder unbrauchbarer Einheit; Diagnose-Download.
- Schont SD-Karten: speichert höchstens alle 10 Minuten, am Ende eines Laufs, um Mitternacht und beim Beenden.
- Icon und Logo (Außengerät mit Lüfter in Verkehrsorange); Home Assistant zeigt sie ab 2026.3.
