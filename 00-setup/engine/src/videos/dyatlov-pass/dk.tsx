import React from "react";
import { AbsoluteFill } from "remotion";
import { T } from "../../styles/dossier/tokens";
import {
  BurnFlash, FilmLayer, Gate, K, MapBase, MapText, PulseMarker, RouteLine,
  Stamp, TypeLabel, WPrint, WorldCam, WorldDesk, useSec,
} from "../../styles/dossier/kit";
import MAP_URALS from "../../../public/dyatlov-pass/map_urals.json";
import MAP_PASS from "../../../public/dyatlov-pass/map_pass.json";
const MAPS: Record<string, unknown> = { urals: MAP_URALS, pass: MAP_PASS };

type Tape = { text: string; t: number; x: number; y: number; size: number; color?: string };
type Lab = { text: string; dt: number; dx: number; dy: number; size: number; color?: string };
type Prn = { src: string; aspect: number; w: number; t: number; r: number; pos: [number, number]; labels: Lab[];
  shrink?: { t: number; x: number; y: number; s: number; r: number } };
type Sta = { text: string; t: number; x: number; y: number; rot: number; size: number };
type Mkp = { x: number; y: number; t: number; label?: string };
export type Chap = {
  start: number; end: number; world: [number, number]; cam: K[]; prints: Prn[]; stamps: Sta[];
  tapes?: Tape[];
  map: null | { mapKey?: string; x: number; y: number; s: number; marks: Mkp[];
    markR?: number; labelSize?: number; contours?: number[][];
    route: { d: string; t: number; dur: number }; texts: { x: number; y: number; text: string; size: number }[] };
};

// A print must exist BEFORE the camera finishes its transit, otherwise every cut
// pans to ~0.5 s of empty desk with the outgoing print clipped at the frame edge
// (46 of those per film reads as a flicker). Drop-in starts one transit early;
// labels still type on the narration cue (p.t + dt), untouched.
const T0 = (p: Prn) => Math.max(0, p.t - 0.55);

const keysFor = (p: Prn): K[] => {
  const t0 = T0(p);
  const k: K[] = [{ t: t0, x: p.pos[0], y: p.pos[1], s: 1, r: p.r }];
  if (p.shrink) k.push({ t: p.shrink.t, x: p.shrink.x, y: p.shrink.y, s: p.shrink.s, r: p.shrink.r });
  else k.push({ t: t0 + 0.2, x: p.pos[0], y: p.pos[1], s: 1, r: p.r });
  return k;
};

const PrintView: React.FC<{ p: Prn }> = ({ p }) => (
  <WPrint src={"dyatlov-pass/" + p.src} aspect={p.aspect} w={p.w} keys={keysFor(p)} t0={T0(p)} from={[0, -90, 7]}>
    {p.labels.map((lb, i) => {
      const red = lb.color === "red";
      const style: React.CSSProperties = red
        ? { left: lb.dx, top: lb.dy, background: T.color.red, color: "#f6eee0" }
        : { left: lb.dx, top: lb.dy };
      return <TypeLabel key={i} text={lb.text} t={p.t + lb.dt} cps={24} size={lb.size} style={style} />;
    })}
  </WPrint>
);

const MapView: React.FC<{ m: NonNullable<Chap["map"]> }> = ({ m }) => {
  const { s } = useSec();
  return (
  <MapBase
    map={MAPS[m.mapKey || "urals"] as never}
    x={m.x}
    y={m.y}
    s={m.s}
    grid={1}
    land={() => "rgba(140,122,86,0.34)"}
    svg={
      <>
        {(m.contours ?? []).map((c, i) => (
          <ellipse key={"c" + i} cx={c[0]} cy={c[1]} rx={c[2]} ry={c[3]}
            fill="none" stroke="rgba(58,44,28,0.30)" strokeWidth={3} />
        ))}
        <RouteLine d={m.route.d} t={m.route.t} dur={m.route.dur} width={11} />
        {m.marks.map((mk, i) => <PulseMarker key={"m" + i} x={mk.x} y={mk.y} t={mk.t} r={m.markR ?? 34} />)}
        {m.texts.map((tx, i) => <MapText key={"t" + i} x={tx.x} y={tx.y} text={tx.text} size={tx.size} />)}
      </>
    }
  >
    {m.marks.map((mk, i) =>
      mk.label && s >= mk.t ? (
        <div key={"l" + i} style={{
          position: "absolute", left: mk.x + 54, top: mk.y - 46,
          fontFamily: T.font.mono, fontWeight: 700, fontSize: m.labelSize ?? 36,
          color: "rgba(32,24,16,0.92)", whiteSpace: "nowrap",
        }}>{mk.label}</div>
      ) : null,
    )}
  </MapBase>
  );
};

export const ChapterView: React.FC<{ ch: Chap }> = ({ ch }) => (
  <AbsoluteFill style={{ background: T.color.desk }}>
    <Gate>
      <WorldCam keys={ch.cam}>
        <div style={{ filter: "brightness(1.35) saturate(1.05)" }}>
          <WorldDesk w={ch.world[0]} h={ch.world[1]} />
        </div>
        {(ch.tapes ?? []).map((tp, i) => {
          const red = tp.color === "red";
          const style: React.CSSProperties = red
            ? { left: tp.x, top: tp.y, background: T.color.red, color: "#f6eee0" }
            : { left: tp.x, top: tp.y };
          return <TypeLabel key={"tp" + i} text={tp.text} t={tp.t} cps={18} size={tp.size} style={style} />;
        })}
        {ch.map ? <MapView m={ch.map} /> : null}
        {ch.prints.map((p, i) => <PrintView key={i} p={p} />)}
        {ch.stamps.map((st, i) => (
          <Stamp key={i} text={st.text} t={st.t} x={st.x} y={st.y} rot={st.rot} size={st.size} />
        ))}
      </WorldCam>
    </Gate>
    <AbsoluteFill style={{
      background: "radial-gradient(ellipse 62% 56% at 46% 44%, rgba(255,214,150,0.07), rgba(255,186,116,0.025) 58%, rgba(0,0,0,0) 100%)",
      mixBlendMode: "screen", pointerEvents: "none",
    }} />
    <BurnFlash t={0} dur={0.4} />
    <FilmLayer vignette={0.80} />
  </AbsoluteFill>
);