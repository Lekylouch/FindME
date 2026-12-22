// Logo et titre en haut à gauche.
export function Brand() {
  return (
    <div className="brand">
      <svg className="brand-logo" viewBox="0 0 32 32" aria-hidden="true">
        <path d="M7 14a7 7 0 1 0 14 0 7 7 0 1 0-14 0M19.5 19.5L26 26" />
      </svg>
      <div>
        <h1>FindME</h1>
        <p>Métro parisien · données 1998–2002</p>
      </div>
    </div>
  );
}
