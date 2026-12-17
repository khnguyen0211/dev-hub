// A machine name coloured by its role in the current project, as the server lists it (members endpoint).
// Unknown machines (removed, or the list failed) stay neutral: the UI never guesses a role.
import { useParams } from "react-router";
import { useMembers } from "../api/use-projects";
import { MachineTag } from "./ui/MachineTag";

export function ProjectMachineTag({ name }: { name: string }) {
  const { project = "" } = useParams();
  const member = useMembers(project).data?.find((m) => m.name === name);
  return <MachineTag name={name} role={member?.role} off={member?.revoked} />;
}
