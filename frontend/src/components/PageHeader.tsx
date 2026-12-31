type PageHeaderProps = {
  title: string;
  sidebarExpanded: boolean;
};

export function PageHeader({ title, sidebarExpanded }: PageHeaderProps) {
  return (
    <header
      className={`fixed inset-x-0 top-[68px] z-20 border-b border-[#1d1d1d] bg-[#080808] px-4 py-2 shadow-lg sm:px-6 md:top-0 md:px-8 ${
        sidebarExpanded ? "md:left-[220px]" : "md:left-16"
      }`}
    >
      <h1 className="text-base font-semibold tracking-tight text-white">
        {title}
      </h1>
    </header>
  );
}
