// Map-art extension: tile improvements (Interstates and major highways, railroads, ports, airports),
// military forts and restricted ground, wonders and protected land, and freight trade routes, each as a static layer
// drawn into the cached map (nothing animates; an idle map draws no frames), with a switch in the "Map" menu.
//
// Data: infrastructure.json, military.json, wonders.json and trade.json (loaded eagerly by main.js right after the
// first frame; app.loadData returns the same promise). A missing file (null) leaves its layers off and their switches
// harmless. Defaults: roads, rail, ports & airports, military and wonders on (roads, rail and hubs only from the region
// view in: see each layer's minRpx), trade routes off.
import { createModel } from "./model.js";
import { makeLayers } from "./layers.js";
import { tips } from "./tips.js";

const TOGGLES = [
  { id: "roads", label: "도로", icon: "t-road", def: true, title: "고속도로와 주요 간선도로 (Natural Earth, 지도 그림)", layers: ["roads"] },
  { id: "rail", label: "철도", icon: "t-rail", def: true, title: "간선·지선 철도 (Natural Earth, 지도 그림)", layers: ["rail"] },
  { id: "hubs", label: "항구·공항", icon: "d-harbor", def: true, title: "Natural Earth의 주요 항구와 공항", layers: ["hubs"] },
  { id: "military", label: "군사 기지", icon: "m-army", def: false, title: "위키데이터에 실린 군사 기지 (요새로 표시)", layers: ["forts", "restricted", "plates"] },
  { id: "wonders", label: "불가사의", icon: "w-landmark", def: true, title: "유네스코 세계유산 (자연·문화)", layers: ["wonders", "protected", "plates"] },
  { id: "trade", label: "교역로", icon: "t-trade", def: false, title: "여섯 나라와 홍콩 사이의 상품 교역 (UN Comtrade 2024)", layers: ["trade"] },
];

export function install(app) {
  const model = createModel(app.w);
  const on = Object.fromEntries(TOGGLES.map((t) => [t.id, t.def]));
  const layers = makeLayers(model, on, { tips, app });
  for (const l of layers) app.registerStaticLayer(l);

  for (const t of TOGGLES) {
    app.ui.addMapToggle({
      id: t.id, label: t.label, icon: t.icon, title: t.title, default: t.def,
      get: () => on[t.id],
      set: (v) => {
        on[t.id] = !!v;
        app.requestDraw();
      },
    });
  }

  const apply = (name, data) => {
    model.setData(name, data);
    app.requestDraw();
  };
  for (const name of ["infrastructure", "military", "wonders", "trade"]) {
    if (app.data[name] !== undefined) apply(name, app.data[name]);
    else app.loadData(name).then((d) => apply(name, d), (err) => console.warn(`map layers: ${name} failed to load`, err));
  }

  // For debugging and the gallery: the model and switches.
  app.mapArt = { model, on, layers };
}
