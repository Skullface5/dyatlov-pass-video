import React from "react";
import { Composition } from "remotion";
import { SelfTest } from "./selftest/SelfTest";
import { DyatlovVideo } from "./videos/dyatlov-pass/Video";
import CHAPTERS from "./videos/dyatlov-pass/chapters.json";
// VIDEO-REGISTRY: Claude adds one <Composition> per video below (id = slug in PascalCase, duration from timeline.json).
const DUR = (CHAPTERS as unknown as { duration: number }).duration;
export const Root: React.FC = () => <>
  <Composition id="SelfTest" component={SelfTest} width={1920} height={1080} fps={30} durationInFrames={120} />
  <Composition id="DyatlovPass" component={DyatlovVideo} width={1920} height={1080} fps={30} durationInFrames={Math.ceil(DUR * 30)} />
</>;