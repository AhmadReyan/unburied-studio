import React from "react";
import { Composition } from "remotion";
import { ReelComposition, ReelProps } from "./ReelComposition";

const defaultProps: ReelProps = {
  videoSrc: "",
  audioSrc: "",
  musicSrc: "",
  musicVolume: 0.16,
  words: [],
  stressWords: [],
  showSafeZone: false,
  durationInFrames: 1500,
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="Reel"
      component={ReelComposition}
      durationInFrames={defaultProps.durationInFrames}
      fps={30}
      width={1080}
      height={1920}
      defaultProps={defaultProps}
      calculateMetadata={({ props }) => ({
        durationInFrames: props.durationInFrames || 1500,
        fps: 30,
        width: 1080,
        height: 1920,
      })}
    />
  );
};
