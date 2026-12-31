import { ServerResources } from "../components/ServerResources";
import { PageHeader } from "../components/PageHeader";

type ResourcesProps = {
  sidebarExpanded: boolean;
};

export function Resources({ sidebarExpanded }: ResourcesProps) {
  return (
    <>
      <PageHeader title="Ressources" sidebarExpanded={sidebarExpanded} />
      <section className="px-4 pb-6 pt-[44px] sm:px-6 md:px-8 md:pb-8 md:pt-[68px]">
        <ServerResources />
      </section>
    </>
  );
}
