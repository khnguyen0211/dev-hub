// Short names for the generated API schemas used by screens.
import type { components } from "./api-types";

type S = components["schemas"];
export type Me = S["MeOut"];
export type Machine = S["MachineOut"];
export type MachineWithToken = S["MachineWithToken"];
export type ProjectSummary = S["ProjectSummary"];
export type Project = S["ProjectOut"];
export type Member = S["MemberOut"];
export type Folder = S["FolderOut"];
export type FolderIn = S["FolderIn"];
export type Overview = S["OverviewOut"];
export type FileEntry = S["FileEntry"];
export type Tree = S["TreeOut"];
export type FileVersion = S["FileVersionOut"];
export type Lines = S["LinesOut"];
export type SearchOut = S["SearchOut"];
export type Revision = S["RevisionOut"];
export type Build = S["BuildOut"];
export type BuildDetail = S["BuildDetail"];
export type Run = S["RunOut"];
export type RunPage = S["RunPage"];
export type LogSlice = S["LogSliceOut"];
export type Activity = S["ActivityOut"];
export type ActivityPage = S["ActivityPage"];
export type ReadinessCheck = S["ReadinessCheck"];
