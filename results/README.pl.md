# Wyniki

[English version](README.md)

Trzy maszyny, te same dwanaście testów, mediany z 10 prób. Każda próba przeszła własną kontrolę danych.
Wszystkie trzy pracowały pod AmigaOS 4.1 na Amidze 1200.

| Test | Co mierzy | Blizzard PPC<br>prawdziwa karta | Pi 4<br>AmiPi603 0.2.0 | Pi 5<br>AmiPi603 dev (pi5ppc25) | Lepiej |
|---|---|---:|---:|---:|---|
| **G01** | Wielokrotny **odczyt** jednej strony 4 KiB: czysta prędkość dostępu z pamięci podręcznej | 14,2 ns | 1,67 ns | 0,77 ns | mniej |
| **G02** | Wielokrotny **zapis** jednej strony 4 KiB | 19,0 ns | 2,62 ns | 2,69 ns | mniej |
| **G03** | **Odczyt** bufora 4 MiB od początku do końca: przepustowość pamięci | 57 MiB/s | 2017 MiB/s | 4984 MiB/s | więcej |
| **G04** | **Zapis** bufora 4 MiB: przepustowość zapisu | 39 MiB/s | 1342 MiB/s | 1422 MiB/s | więcej |
| **G05** | **Odczyt** po jednym słowie z każdej strony 32 MiB w losowej kolejności: każdy dostęp wymaga nowego tłumaczenia adresu (TLB) | 1314 ns | 41 ns | 40 ns | mniej |
| **G06** | Jak G05, ale **zapis** | 1340 ns | 57 ns | 89 ns | mniej |
| **G07** | **Pogoń za wskaźnikiem** po stronach 32 MiB: każdy odczyt podaje adres następnego, więc nic nie da się przewidzieć; czysty koszt chybienia w TLB | 1241 ns | 178 ns | 129 ns | mniej |
| **G08** | **Pierwszy i drugi przebieg** po tych samych stronach 32 MiB: zimne i rozgrzane tłumaczenia adresów | 1221 / 1221 ns | 36 / 25 ns | 45 / 33 ns | mniej |
| **G09** | **Przydział i zwolnienie** pamięci przez system (`AllocVecTagList` + `FreeVec`) | 98,9 µs | 109,0 µs | 33,4 µs | mniej |
| **G10** | **Przełączenie zadań**: wiadomość do drugiego zadania i odpowiedź z powrotem; praca jądra, przerwań i wyjątków | 29,7 µs | 50,5 µs | 20,2 µs | mniej |
| **G11** | **Kopiowanie** między dwoma buforami 4 MiB | 23 MiB/s | 1411 MiB/s | 1338 MiB/s | więcej |
| **G12** | **Wywołania kodu rozrzuconego na 64 stronach**: tłumaczenie adresów i pamięć podręczna instrukcji | 439 ns | 254 ns | 91 ns | mniej |

ns — nanosekunda (miliardowa część sekundy); µs — mikrosekunda (milionowa część sekundy).

**W jednym zdaniu:** emulacja wielokrotnie wyprzedza prawdziwą kartę w pracy z pamięcią (G01–G08, G11, G12),
ale Pi 4 jest wolniejsze od oryginału w przełączaniu zadań (G10), a w przydziale pamięci (G09) wychodzi mniej
więcej remis. Te testy zależą głównie od wyjątków, przerwań i przełączania trybów procesora, czyli najdroższych
w emulacji elementów. Wersja na Pi 5 jest szybsza od prawdziwej karty we wszystkich testach.

## Maszyny

| Kolumna | Sprzęt | Oprogramowanie | Dane |
|---|---|---|---|
| Blizzard PPC | Amiga 1200 z kartą Blizzard PPC, prawdziwy PowerPC 603e; zegar timebase 15,0049 MHz | AmigaOS 4.1; GuestBenchGUI, pełna seria (Full sweep) | [blizzard-ppc.jsonl](blizzard-ppc.jsonl) |
| Pi 4 | Amiga 1200, PiStorm32-lite, Raspberry Pi 4 | Konfiguracja firmware [AmiPi603](https://github.com/itk80/AmiPi603) 0.2.0 (bez zmian w 0.2.1): emulowana Blizzard PPC z 603e, programowy TLB 128 MiB danych / 16 MiB kodu; AmigaOS 4.1 FE Update 3; GuestBench (Shell), ta sama seria | [amipi603-0.2-pi4.jsonl](amipi603-0.2-pi4.jsonl) |
| Pi 5 | Amiga 1200, PiStorm32-lite, Raspberry Pi 5 (2 GB, Active Cooler) | Rozwojowa wersja AmiPi603 pi5ppc25 (niewydana): programowy TLB 256 MiB danych / 16 MiB kodu; AmigaOS 4.1 FE Update 3, Workbench 1920×1080; GuestBenchGUI, pełna seria | [amipi603-dev-pi5.jsonl](amipi603-dev-pi5.jsonl) |

Taktowanie procesora Blizzard PPC, ilość pamięci i wersja aktualizacji AmigaOS nie zostały zapisane razem
z wynikami. Każda maszyna — jeden przebieg; największy rozrzut między startami ma G09.

## Odtworzenie tabeli

```sh
python3 tools/compare.py "Blizzard PPC=results/blizzard-ppc.jsonl" \
    "Pi 4=results/amipi603-0.2-pi4.jsonl" "Pi 5=results/amipi603-dev-pi5.jsonl"
```

Własną maszynę dodasz kolejnym argumentem `"Nazwa=plik.jsonl"`. Wyniki z innych prawdziwych maszyn PowerPC
(CyberStorm PPC, Blizzard 604e, AmigaOne, X1000, X5000, Sam) chętnie przyjmę w zgłoszeniach (issues).
