import React from "react";
import { Composition } from "remotion";
import { ReelComposition, ReelProps } from "./ReelComposition";
import { VarnaDemoComposition, VarnaDemoProps } from "./VarnaDemo";
import { VarnaFullDocComposition, VarnaFullDocProps } from "./varna/VarnaFullDoc";
import { ConstantinopleFull, FILM_FRAMES, calcFull } from "./constantinople/ConstantinopleFull";
import { DraculaFull, FILM_FRAMES as DRACULA_FRAMES, calcFull as calcDracula } from "./dracula/DraculaFull";
import { AetherFull, FILM_FRAMES as AETHER_FRAMES, calcFull as calcAether } from "./aether/AetherFull";
import { AetherShort1, SHORT1_FRAMES } from "./aether/Short1";
import { AetherShort2, SHORT2_FRAMES } from "./aether/Short2";
import { AetherShort3, SHORT3_FRAMES } from "./aether/Short3";
import { AetherShort4, SHORT4_FRAMES } from "./aether/Short4";
import { AetherShort5, SHORT5_FRAMES } from "./aether/Short5";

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

const defaultVarnaFullProps: VarnaFullDocProps = {
  durationInFrames: 21000,
  endScreenStartFrame: 20520,
  chapters: [
    { index: 1, title: "The Torn Treaty on a Spear", start_s: 0, end_s: 77, start_frame: 0, end_frame: 2310 },
    { index: 2, title: "The Winter War and the Boy Sultan", start_s: 77, end_s: 194, start_frame: 2310, end_frame: 5820 },
    { index: 3, title: "The Papal Loophole and the March South", start_s: 194, end_s: 306, start_frame: 5820, end_frame: 9180 },
    { index: 4, title: "One Gold Coin Per Soldier", start_s: 306, end_s: 415, start_frame: 9180, end_frame: 12450 },
    { index: 5, title: "The Trap at Varna", start_s: 415, end_s: 513, start_frame: 12450, end_frame: 15390 },
    { index: 6, title: "Victory Snatched Into Disaster", start_s: 513, end_s: 630, start_frame: 15390, end_frame: 18900 },
    { index: 7, title: "Four Centuries Decided in One Afternoon", start_s: 630, end_s: 700, start_frame: 18900, end_frame: 21000 },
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
      <Composition
        id="VarnaFullDoc"
        component={VarnaFullDocComposition}
        durationInFrames={defaultVarnaFullProps.durationInFrames}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={defaultVarnaFullProps}
        calculateMetadata={({ props }) => ({
          durationInFrames: props.durationInFrames || 21000,
          fps: 30,
          width: 1920,
          height: 1080,
        })}
      />
      <Composition
        id="ConstantinopleFull"
        component={ConstantinopleFull}
        durationInFrames={FILM_FRAMES}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{ manifest: [] }}
        calculateMetadata={calcFull}
      />
      <Composition
        id="DraculaFull"
        component={DraculaFull}
        durationInFrames={DRACULA_FRAMES}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{ manifest: [] }}
        calculateMetadata={calcDracula}
      />
      <Composition
        id="AetherFull"
        component={AetherFull}
        durationInFrames={AETHER_FRAMES}
        fps={30}
        width={1920}
        height={1080}
        defaultProps={{ manifest: [] }}
        calculateMetadata={calcAether}
      />
      <Composition id="AetherShort1" component={AetherShort1} durationInFrames={SHORT1_FRAMES} fps={30} width={1080} height={1920} />
      <Composition id="AetherShort2" component={AetherShort2} durationInFrames={SHORT2_FRAMES} fps={30} width={1080} height={1920} />
      <Composition id="AetherShort3" component={AetherShort3} durationInFrames={SHORT3_FRAMES} fps={30} width={1080} height={1920} />
      <Composition id="AetherShort4" component={AetherShort4} durationInFrames={SHORT4_FRAMES} fps={30} width={1080} height={1920} />
      <Composition id="AetherShort5" component={AetherShort5} durationInFrames={SHORT5_FRAMES} fps={30} width={1080} height={1920} />
    </>
  );
};
