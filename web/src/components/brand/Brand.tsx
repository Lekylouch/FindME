// Logo et titre en haut à gauche.
export function Brand() {
  return (
    <div className="brand">
      <svg className="brand-logo" viewBox="0 0 32 32" aria-hidden="true">
        <path d="M8 23l6-13 4 10 6-11" />
      </svg>
      <div>
        <h1>Tracé</h1>
        <p>Métro parisien · données 1998–2002</p>
      </div>
    </div>
  );
}
