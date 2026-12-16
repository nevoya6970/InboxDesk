'use client';

interface TabBarProps {
  activeTab: string;
  onTabChange: (tab: string) => void;
  criticalCounts?: Record<string, number>;
}

export default function TabBar({ activeTab, onTabChange, criticalCounts = {} }: TabBarProps) {
  const tabs = [
    { id: 'sumar', label: 'Sumar' },
    { id: 'reports', label: 'Rapoarte' },
  ];

  return (
    <div className="tabs" role="tablist">
      {tabs.map((tab) => (
        <button
          key={tab.id}
          role="tab"
          aria-selected={activeTab === tab.id}
          className="tab"
          onClick={() => onTabChange(tab.id)}
        >
          {tab.label}
          {(criticalCounts[tab.id] || 0) > 0 && (
            <span className="cnt">{criticalCounts[tab.id]}</span>
          )}
        </button>
      ))}
    </div>
  );
}
