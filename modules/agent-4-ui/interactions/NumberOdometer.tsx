"use client";

/** Rolling digits. Columns are keyed from the right so existing places keep animating when length changes. */
export function NumberOdometer({ value, unit, prefix, digits = 0, className }: {
  value: number; unit?: string; prefix?: string; digits?: number; className?: string;
}) {
  const text = value.toLocaleString("en-US", { minimumFractionDigits: digits, maximumFractionDigits: digits });
  const chars = [...text], n = chars.length;
  return (
    <span className={"odo " + (className ?? "")}>
      <span className="sr-only">{`${prefix ?? ""}${text}${unit ? " " + unit : ""}`}</span>
      <span className="odo-vis" aria-hidden>
        {prefix && <span className="odo-s">{prefix}</span>}
        {chars.map((c, i) => /\d/.test(c) ? (
          <span key={n - i} className="odo-col">
            <span className="odo-strip" style={{ transform: `translateY(${-Number(c) * 1.1}em)` }}>
              {[0, 1, 2, 3, 4, 5, 6, 7, 8, 9].map((d) => <span key={d} className="odo-d">{d}</span>)}
            </span>
          </span>
        ) : <span key={n - i} className="odo-s">{c}</span>)}
        {unit && <span className="odo-unit">{unit}</span>}
      </span>
    </span>
  );
}
