import React, { useState } from "react";
import { createRoot } from "react-dom/client";
import { geoOrthographic, geoPath, geoGraticule10 } from "d3-geo";
import { feature } from "topojson-client";
import land from "world-atlas/land-110m.json";
import { VarunaChat, type GlobeCommand } from "./Chat";
import "./demo.css";
const continents = feature(land as any, land.objects.land as any);
function Demo() {
  const [focus, move] = useState<[number, number]>([77, 21]),
    [status, show] = useState("India · overview");
  const projection = geoOrthographic()
    .translate([300, 300])
    .scale(256)
    .rotate([-focus[0], -focus[1]]);
  const draw = geoPath(projection);
  function execute(cmd: GlobeCommand) {
    const p = cmd.payload;
    if (cmd.action === "fly_to")
      move([Number(p.longitude), Number(p.latitude)]);
    if (cmd.action === "reset_view") move([77, 21]);
    show(
      [cmd.action, p.layer || p.day || p.region || p.left]
        .filter(Boolean)
        .join(" · ")
        .replaceAll("_", " "),
    );
  }
  return (
    <main className="demo">
      <aside>
        <div className="brand">
          ◉ &nbsp; VARUNA <small>01 / CHAT</small>
        </div>
        <svg
          viewBox="0 0 600 600"
          role="img"
          aria-label="Earth command preview"
        >
          <defs>
            <radialGradient id="ocean" cx=".34" cy=".3" r=".74">
              <stop stopColor="#195864" />
              <stop offset="1" stopColor="#061d30" />
            </radialGradient>
            <pattern
              id="dots"
              width="3"
              height="3"
              patternUnits="userSpaceOnUse"
            >
              <circle cx="1" cy="1" r="1" fill="#91d9c4" />
            </pattern>
          </defs>
          <circle
            cx="300"
            cy="300"
            r="278"
            fill="none"
            stroke="#679695"
            strokeDasharray="1 5"
          />
          <circle
            cx="300"
            cy="300"
            r="256"
            fill="url(#ocean)"
            stroke="#589895"
          />
          <path
            d={draw(geoGraticule10()) || ""}
            fill="none"
            stroke="#8dc8cb"
            opacity=".27"
            strokeWidth=".6"
          />
          <path
            d={draw(continents) || ""}
            fill="url(#dots)"
            stroke="#8ac9b8"
            strokeWidth=".45"
          />
          <circle cx="300" cy="300" r="21" fill="#eeb36744" stroke="#ffca76" />
          <circle cx="300" cy="300" r="6" fill="#ffcf75" />
        </svg>
        <div className="readout">
          COMMAND PREVIEW<p>{status}</p>
          {focus[1].toFixed(3)}° N &nbsp; / &nbsp; {focus[0].toFixed(3)}° E
        </div>
      </aside>
      <VarunaChat
        demo={!location.search.includes("connected=1")}
        onCommand={execute}
      />
    </main>
  );
}
createRoot(document.getElementById("root")!).render(<Demo />);
