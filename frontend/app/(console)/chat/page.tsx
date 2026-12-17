import { ActivityLog } from "@/components/console/ActivityLog";
import { AgentsPanel } from "@/components/console/AgentsPanel";
import { ChatThread } from "@/components/console/ChatThread";
import { ComplementsPanel } from "@/components/console/ComplementsPanel";
import { Composer } from "@/components/console/Composer";
import { Drawer } from "@/components/console/Drawer";
import { WorkflowBand } from "@/components/console/WorkflowBand";

export default function ChatPage() {
  return (
    <div className="grid h-full xl:grid-cols-[minmax(0,1fr)_330px]">
      <main className="flex min-h-0 min-w-0 flex-col gap-3 p-3">
        <WorkflowBand />
        <ChatThread />
        <Composer />
      </main>
      <Drawer side="right" inlineFrom="xl" label="Activité, agents et compléments" className="xl:border-l xl:border-line">
        <ActivityLog />
        <AgentsPanel />
        <ComplementsPanel />
      </Drawer>
    </div>
  );
}
