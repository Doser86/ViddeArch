# Układ współrzędnych i tyczenie

## Powiązanie projektu z mapą
**Opcje → Ustawienia projektu → Układ współrzędnych i punkt zerowy …** wiąże punkt zerowy projektu (0, 0, 0) z punktem na mapie:
- układ: EUREF89 UTM strefa 32, 33 lub 35 albo NTM strefa 5–30
- północ, wschód i wysokość w NN2000
- obrót: kąt od osi wschodniej mapy do osi x projektu, przeciwnie do ruchu wskazówek zegara

**Zaproponuj z szerokości i długości geograficznej** oblicza punkt z informacji o projekcie, uwzględniając zbieżność południków i kąt północy. Współrzędne są zapisywane w pliku IFC. Pasek stanu pokazuje N i E kursora, a plan sytuacyjny otrzymuje znacznik punktu zerowego. Przed użyciem w projekcie sprawdź na znanym punkcie.

## Plan tyczenia i dane tyczenia
Gdy układ współrzędnych jest ustawiony, mapa projektu otrzymuje **Plan tyczenia** z ponumerowanymi narożnikami obrysu, słupami i przecięciami osi oraz tabelą N, E i H. **Ustawienia projektu → Dane tyczenia (CSV) …** zapisuje listę punktów dla geodety.

## Osie
<!-- verktøy: akse, aksesystem -->
**Oś** i **System osi** tworzą siatkę. Osie są widoczne na wszystkich rzutach, a ich przecięcia wchodzą do tyczenia.

## Północ
<!-- verktøy: nord -->
**Wskaż północ** (w Adnotacjach i w ustawieniach projektu) ustawia północ dwoma kliknięciami na rzucie: kliknij punkt, a potem punkt dokładnie na północ – na przykład wzdłuż strzałki północy lub siatki na podkładzie mapy albo wzdłuż granicy o znanym kierunku. Kąt jest zapisywany w projekcie, a strzałka północy, studium nasłonecznienia i cieni oraz układ współrzędnych go używają. **Północ jest u góry** ustawia północ prosto do góry na rzucie jednym kliknięciem. Przewodnik i jakość IFC przypominają o tym, dopóki północ nie zostanie ustawiona.
