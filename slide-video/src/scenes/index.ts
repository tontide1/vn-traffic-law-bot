import type { FC } from "react";
import { Cover } from "./01-cover";
import { Project } from "./02-project";
import { Questions } from "./03-questions";
import { Legend } from "./04-legend";
import { Rq1 } from "./05-rq1";
import { Rq2 } from "./06-rq2";
import { Rq3 } from "./07-rq3";
import { Rq4 } from "./08-rq4";
import { Total } from "./09-total";
import { Day } from "./10-day";
import { ResRq2 } from "./11-res-rq2";
import { ResKnee } from "./12-res-knee";
import { ResRq4 } from "./13-res-rq4";
import { ResRq4Tier } from "./14-res-rq4-tier";
import { ResRq1 } from "./15-res-rq1";
import { ResRq3 } from "./16-res-rq3";
import { Paper } from "./17-paper";
import { Limit1 } from "./18-limit-1";
import { Limit2 } from "./19-limit-2";
import { Agent1 } from "./20-agent-1";
import { Agent2 } from "./21-agent-2";
import { Agent3 } from "./22-agent-3";
import { Approved } from "./23-approved";
import { Next } from "./24-next";

// Thứ tự phải khớp src/data/narration.json.
export const SCENES: FC[] = [
  Cover, Project, Questions, Legend, Rq1, Rq2, Rq3, Rq4, Total, Day,
  ResRq2, ResKnee, ResRq4, ResRq4Tier, ResRq1, ResRq3, Paper, Limit1, Limit2,
  Agent1, Agent2, Agent3, Approved, Next,
];
