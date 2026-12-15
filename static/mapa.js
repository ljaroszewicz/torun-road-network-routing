"use strict";

const panel = document.querySelector("aside");
const element = id => document.getElementById(id);
const kolory = JSON.parse(panel.dataset.kolory);
const wyborAlgorytmu = element("algorytm");
const widocznoscTras = document.querySelectorAll("input[name=trasa]");
const punkty = { start: null, cel: null };
let tryb = "przesuwanie";
let gotowe = false;
let zajete = false;
let urlEksportu = null;
let widokZmieniony = false;
let podkladNiedostepny = false;
let uzytoGrafuAwaryjnego = false;

const mapa = L.map("mapa", { preferCanvas: true }).setView([53.0138, 18.5984], 12);
mapa.on("movestart", () => { widokZmieniony = true; });

const autorstwoOSM = '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>';
mapa.attributionControl.addAttribution(autorstwoOSM);
const podklad = L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
  maxNativeZoom: 19,
  maxZoom: 20,
}).addTo(mapa);

let wczytanoKafelek = false;
podklad.on("tileload", () => { wczytanoKafelek = true; });
podklad.on("load", () => {
  podkladNiedostepny = !wczytanoKafelek;
  pokazGrafAwaryjny();
});

mapa.createPane("siec").style.zIndex = 350;
mapa.createPane("punkty").style.zIndex = 450;
const siec = L.geoJSON(null, {
  pane: "siec", interactive: false, style: { color: "#465e70", weight: 2, opacity: .7 }
});
const warstwyTras = {};
// Szersza linia pozostaje widoczna po bokach, gdy przebiegi się pokrywają.
for (const [kolejnosc, [wariant, szerokosc]] of [
  ["Najszybsza", 10], ["Najkrotsza", 7], ["Alternatywna", 4],
].entries()) {
  mapa.createPane(wariant).style.zIndex = 410 + kolejnosc;
  warstwyTras[wariant] = L.geoJSON(null, {
    pane: wariant,
    interactive: false,
    style: { color: kolory[wariant], weight: szerokosc },
  });
}
const znaczniki = L.layerGroup().addTo(mapa);
let siecWczytana = false;

async function pobierz(url, dane) {
  const opcje = dane === undefined ? {} : {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(dane)
  };
  const odpowiedz = await fetch(url, opcje);
  const wynik = await odpowiedz.json().catch(() => null);
  if (!odpowiedz.ok || wynik === null) {
    throw new Error(wynik?.blad || "Serwer nie zwrócił danych. Sprawdź komunikaty w PyCharm.");
  }
  return wynik;
}

function komunikat(tresc = "", blad = false) {
  element("status").textContent = tresc;
  element("status").classList.toggle("blad", blad);
}

function przyciski() {
  element("eksport").disabled = zajete || !urlEksportu;
  element("oblicz").disabled = !gotowe || zajete || !punkty.start || !punkty.cel;
  element("wyczysc").disabled = zajete || (!punkty.start && !punkty.cel);
  wyborAlgorytmu.disabled = zajete;
}

function rysujPunkty() {
  znaczniki.clearLayers();
  for (const [klucz, punkt] of Object.entries(punkty)) {
    element(klucz).textContent = punkt ? `${Math.round(punkt.odleglosc_m)} m od drogi` : "Brak punktu";
    if (!punkt) continue;

    const wybrany = [punkt.lat, punkt.lon];
    const kolor = klucz === "start" ? "#087452" : "#b12f3d";
    const opcje = { color: kolor, pane: "punkty" };
    L.polyline([wybrany, punkt.pozycja], { ...opcje, dashArray: "5 5", interactive: false }).addTo(znaczniki);
    L.circleMarker(punkt.pozycja, { ...opcje, radius: 4, fillOpacity: 1, interactive: false }).addTo(znaczniki);
    L.circleMarker(wybrany, { ...opcje, radius: 8, fillOpacity: .65 })
      .bindTooltip(klucz === "start" ? "Start" : "Cel").addTo(znaczniki);
  }
}

function pokazTrase(pole) {
  const warstwa = warstwyTras[pole.value];
  if (!pole.disabled && pole.checked) {
    warstwa.addTo(mapa);
  } else {
    warstwa.remove();
  }
}

function rysujTrasy(trasy, algorytm) {
  urlEksportu = trasy?.eksport_url || null;
  for (const pole of widocznoscTras) {
    const wariant = pole.value;
    const warstwa = warstwyTras[wariant];
    const trasa = trasy?.[wariant];
    const metryki = element(`metryki-${wariant}`);
    warstwa.clearLayers();
    pole.disabled = !trasa;
    metryki.hidden = !trasy;

    if (trasa) {
      warstwa.addData(trasa.geometria);
      const dystans = (trasa.dystans_m / 1000).toLocaleString("pl-PL", {
        minimumFractionDigits: 2, maximumFractionDigits: 2
      });
      const czas = (trasa.czas_s / 60).toLocaleString("pl-PL", {
        minimumFractionDigits: 1, maximumFractionDigits: 1
      });
      let opis = wariant === "Najkrotsza" ? ` · ${algorytm}` : "";
      if (wariant === "Alternatywna" && trasy.Najszybsza){
      const roznica = Math.max(
        0, (trasa.czas_s - trasy.Najszybsza.czas_s) / 60
      ).toLocaleString("pl-PL", {
        minimumFractionDigits:1,
        maximumFractionDigits:1
      });
      const procent = Math.round(trasa.wspolne * 100);

      opis += ` · +${roznica} min względem najszybszej`;
      opis += ` · ${procent}% wspólnego przebiegu`;
    }
    metryki.textContent = `${dystans} km · ${czas} min${opis}`;
    } else {
      metryki.textContent = wariant === "Alternatywna"
        ? "Brak odrębnego wariantu"
        : "Brak połączenia";
    }
    pokazTrase(pole);
  }
}

for (const opcja of document.querySelectorAll("input[name=tryb]")) {
  opcja.addEventListener("change", () => {
    tryb = opcja.value;
    mapa.getContainer().classList.toggle("wybieranie", tryb !== "przesuwanie");
    const podpowiedzi = {
      przesuwanie: "Przeciągnij mapę lub wybierz Start albo Cel.",
      start: "Kliknij na mapie, aby wskazać Start.",
      cel: "Kliknij na mapie, aby wskazać Cel."
    };
    element("podpowiedz").textContent = podpowiedzi[tryb];
  });
}

mapa.on("click", async ({ latlng }) => {
  if (!gotowe || zajete || tryb === "przesuwanie") return;
  const klucz = tryb;
  const { lat, lng } = latlng.wrap();
  const pozycja = { lat, lon: lng };
  zajete = true;
  przyciski();
  komunikat("Szukam najbliższej drogi…");
  try {
    const dopasowanie = await pobierz(panel.dataset.apiPunkt, pozycja);
    punkty[klucz] = { ...pozycja, ...dopasowanie };
    rysujPunkty();
    rysujTrasy(null);
    komunikat();
  } catch (blad) {
    komunikat(blad.message, true);
  } finally {
    zajete = false;
    przyciski();
  }
});

element("oblicz").addEventListener("click", async () => {
  const algorytm = wyborAlgorytmu.value;
  const nazwa = wyborAlgorytmu.selectedOptions[0].textContent;
  zajete = true;
  rysujTrasy(null);
  przyciski();
  komunikat("Obliczam trasy…");
  try {
    const trasy = await pobierz(panel.dataset.apiTrasy, { ...punkty, algorytm });
    rysujTrasy(trasy, nazwa);
    komunikat();
  } catch (blad) {
    komunikat(blad.message, true);
  } finally {
    zajete = false;
    przyciski();
  }
});

// Pobieramy zapisane wyniki, także gdy ich warstwy są ukryte na mapie.
element("eksport").addEventListener("click", async () => {
  if (!urlEksportu || zajete) return;
  zajete = true;
  przyciski();
  komunikat("Przygotowuję pliki GPKG…");
  try {
    const odpowiedz = await fetch(urlEksportu);
    if (!odpowiedz.ok) {
      const blad = await odpowiedz.json().catch(() => null);
      throw new Error(blad?.blad || "Nie udało się pobrać eksportu.");
    }
    const plik = await odpowiedz.blob();
    const adres = URL.createObjectURL(plik);
    const link = document.createElement("a");
    link.href = adres;
    link.download = "trasy_gpkg.zip";
    document.body.appendChild(link);
    link.click();
    link.remove();
    setTimeout(() => URL.revokeObjectURL(adres), 10000);
    komunikat("Przekazano ZIP do pobrania. Rozpakuj go, aby otworzyć GPKG w GIS.");
  } catch (blad) {
    komunikat(blad.message, true);
  } finally {
    zajete = false;
    przyciski();
  }
});

wyborAlgorytmu.addEventListener("change", () => {
  rysujTrasy(null);
  przyciski();
});

for (const pole of widocznoscTras) {
  pole.addEventListener("change", () => pokazTrase(pole));
}
element("wyczysc").addEventListener("click", () => {
  punkty.start = null;
  punkty.cel = null;
  rysujPunkty();
  rysujTrasy(null);
  przyciski();
  komunikat();
});

async function pokazGraf() {
  const target = element("graf");
  if (!target.checked) {
    siec.remove();
    return;
  }
  target.disabled = true;
  try {
    if (!siecWczytana) {
      const geometria = await pobierz(panel.dataset.apiLinie);
      siec.addData(geometria);
      siecWczytana = true;
    }
    siec.addTo(mapa);
  } catch (blad) {
    target.checked = false;
    komunikat(blad.message, true);
  } finally {
    target.disabled = false;
  }
}

element("graf").addEventListener("change", pokazGraf);

async function pokazGrafAwaryjny() {
  if (!gotowe || !podkladNiedostepny || uzytoGrafuAwaryjnego) return;
  uzytoGrafuAwaryjnego = true;
  const poleGrafu = element("graf");
  if (!poleGrafu.checked) {
    poleGrafu.checked = true;
    await pokazGraf();
  }
  if (siecWczytana) {
    komunikat("Podkład OpenStreetMap jest niedostępny. Wyświetlam lokalną sieć dróg.");
  }
}

async function uruchom() {
  try {
    const graf = await pobierz(panel.dataset.apiGraf);
    if (!widokZmieniony) mapa.fitBounds(graf.zasieg, { padding: [24, 24], maxZoom: 15 });
    element("liczniki").textContent =
      `${graf.wezly.toLocaleString("pl-PL")} węzłów · ${graf.krawedzie.toLocaleString("pl-PL")} krawędzi`;
    gotowe = true;
    komunikat();
    element("graf").disabled = false;
    await pokazGrafAwaryjny();
  } catch (blad) {
    komunikat(blad.message, true);
  }
}

uruchom();
