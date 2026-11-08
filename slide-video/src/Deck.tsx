import { Audio } from "@remotion/media";
import type { ReactNode } from "react";
import { AbsoluteFill, interpolate, Series, staticFile, useCurrentFrame, useVideoConfig } from "remotion";
import audioDurations from "./data/audio.json";
import slides from "./data/narration.json";
import { C } from "./design/theme";
import { SCENES } from "./scenes";

export const FPS = 30;
// Nghỉ sau khi đọc xong để mắt bắt kịp con số cuối trước khi cắt sang slide sau.
const TAIL_SECONDS = 0.55;
const MIN_SECONDS = 5.5;

const durations = audioDurations as Record<string, number>;

export const SLIDE_DURATIONS = slides.map((s) =>
  Math.round(Math.max(MIN_SECONDS, (durations[s.id] ?? 6) + TAIL_SECONDS) * FPS),
);

export const TOTAL_FRAMES = SLIDE_DURATIONS.reduce((a, b) => a + b, 0);

const FadeOut: React.FC<{ duration: number; children: ReactNode }> = ({ duration, children }) => {
  const frame = useCurrentFrame();
  return (
    <AbsoluteFill
      style={{
        opacity: interpolate(frame, [duration - 8, duration - 1], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
        }),
      }}
    >
      {children}
    </AbsoluteFill>
  );
};

const Progress: React.FC = () => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  return (
    <div style={{ position: "absolute", left: 0, bottom: 0, height: 2, width: "100%", background: C.deep }}>
      <div style={{ height: 2, background: C.son, width: `${((frame + 1) / durationInFrames) * 100}%` }} />
    </div>
  );
};

export const Deck: React.FC = () => {
  return (
    <AbsoluteFill style={{ backgroundColor: C.paper }}>
      <Series>
        {slides.map((slide, i) => {
          const Scene = SCENES[i];
          return (
            <Series.Sequence key={slide.id} durationInFrames={SLIDE_DURATIONS[i]}>
              <FadeOut duration={SLIDE_DURATIONS[i]}>
                <Scene />
              </FadeOut>
              <Audio src={staticFile(`audio/${slide.id}.wav`)} />
            </Series.Sequence>
          );
        })}
      </Series>
      <Progress />
    </AbsoluteFill>
  );
};
