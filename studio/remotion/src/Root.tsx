import React from "react";
import { Composition } from "remotion";
import { ReelComposition, ReelProps } from "./ReelComposition";
import { VarnaDemoComposition, VarnaDemoProps } from "./VarnaDemo";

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

const defaultVarnaProps: VarnaDemoProps = {
  audioSrc: "",
  durationInFrames: 2254,
  beats: [
    { id: 1, title: "Beat 1", start_s: 0, end_s: 15.56, start_frame: 0, end_frame: 467 },
    { id: 2, title: "Beat 2", start_s: 15.56, end_s: 26.63, start_frame: 467, end_frame: 799 },
    { id: 3, title: "Beat 3", start_s: 26.63, end_s: 41.48, start_frame: 799, end_frame: 1244 },
    { id: 4, title: "Beat 4", start_s: 41.48, end_s: 53.37, start_frame: 1244, end_frame: 1601 },
    { id: 5, title: "Beat 5", start_s: 53.37, end_s: 75.13, start_frame: 1601, end_frame: 2254 },
  ],
};

export const RemotionRoot: React.FC = () => {
  return (
    <>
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
      <Composition
        id="VarnaDemo"
        component={VarnaDemoComposition}
        durationInFrames={defaultVarnaProps.durationInFrames}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultVarnaProps}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames || 2254,
          fps: 30,
          width: 1920,
          height: 1080,
        })}
      />
    </>
  );
};
