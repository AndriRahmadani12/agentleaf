const SHOWN_SLIPS = 4;

interface FolderProps {
  name: string;
  /** What is filed inside, the first few are shown on the front. */
  slips: string[];
  slipsLabel: string;
  emptyText: string;
  url: string | null;
  onOpen: () => void;
}

export function Folder({ name, slips, slipsLabel, emptyText, url, onOpen }: FolderProps) {
  const hidden = slips.length - SHOWN_SLIPS;
  return (
    <li className="folder">
      <h3 className="folder-tab">
        <button type="button" onClick={onOpen}>
          {name}
        </button>
      </h3>
      <div className="folder-body">
        <ul className="slips" aria-label={slipsLabel}>
          {slips.slice(0, SHOWN_SLIPS).map((slip) => (
            <li key={slip}>{slip}</li>
          ))}
          {hidden > 0 && <li className="more">{hidden} more</li>}
          {slips.length === 0 && <li className="more">{emptyText}</li>}
        </ul>
        <p className="folder-foot">
          <span className="status ok">Connected</span>
          {url && <span className="mcp-url">{new URL(url).host}</span>}
        </p>
      </div>
    </li>
  );
}
