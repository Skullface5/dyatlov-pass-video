import React from "react";
import { AbsoluteFill, Audio, Sequence, staticFile, useVideoConfig } from "remotion";
import CHAPTERS from "./chapters.json";
import { ChapterView, Chap } from "./dk";

export const DyatlovVideo: React.FC = () => {
  const { fps } = useVideoConfig();
  const data = CHAPTERS as unknown as { duration: number; chapters: Chap[] };
  return (
    <AbsoluteFill style={{ background: "#000" }}>
      {data.chapters.map((ch, i) => {
        const from = Math.round(ch.start * fps);
        const dur = Math.max(1, Math.round((ch.end - ch.start) * fps));
        return (
          <Sequence key={i} from={from} durationInFrames={dur} name={`Ch${i + 1}`}>
            <ChapterView ch={ch} />
          </Sequence>
        );
      })}
      <Audio src={staticFile("dyatlov-pass/mix.mp3")} />
    </AbsoluteFill>
  );
};