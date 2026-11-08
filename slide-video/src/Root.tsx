import { Composition } from "remotion";
import { Deck, FPS, TOTAL_FRAMES } from "./Deck";

export const RemotionRoot: React.FC = () => {
  return <Composition id="Report" component={Deck} durationInFrames={TOTAL_FRAMES} fps={FPS} width={1280} height={720} />;
};
