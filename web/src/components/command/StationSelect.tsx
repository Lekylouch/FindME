import type { StationGroup } from "../../api/types";

type Props = {
  label: string;
  kind: "from" | "to";
  value: string;
  stations: StationGroup[];
  onChange: (name: string) => void;
};

// <select> natif : accessible au clavier, et on peut taper le nom pour chercher.
export function StationSelect({ label, kind, value, stations, onChange }: Props) {
  return (
    <label className="field">
      <span className={`dot dot-${kind}`} aria-hidden="true" />
      <span className="field-label">{label}</span>
      <select value={value} onChange={(e) => onChange(e.target.value)}>
        {stations.map((s) => (
          <option key={s.name} value={s.name}>
            {s.name}
          </option>
        ))}
      </select>
    </label>
  );
}
