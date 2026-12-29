interface TabsProps<T extends string> {
  tabs: { id: T; label: string }[];
  current: T;
  onChange: (id: T) => void;
}

export function Tabs<T extends string>({ tabs, current, onChange }: TabsProps<T>) {
  return (
    <div className="tabs" role="tablist">
      {tabs.map((t) => (
        <button
          key={t.id}
          className="tab"
          role="tab"
          type="button"
          aria-selected={current === t.id}
          onClick={() => onChange(t.id)}
        >
          {t.label}
        </button>
      ))}
    </div>
  );
}
