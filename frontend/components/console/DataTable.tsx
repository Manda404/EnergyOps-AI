export function DataTable({ rows, empty = "Aucune donnée disponible." }: { rows: Record<string, unknown>[]; empty?: string }) {
  if (!rows.length) return <p className="p-3 text-sm text-muted">{empty}</p>;
  const columns = Object.keys(rows[0]);
  return (
    <div className="overflow-auto">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr>
            {columns.map((column) => (
              <th key={column} scope="col" className="sticky top-0 border-b border-line bg-panel px-3 py-2 text-left font-mono text-xs font-semibold text-primary">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-line last:border-0">
              {columns.map((column) => (
                <td key={column} className="px-3 py-2 align-top">
                  {formatCell(row[column])}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function formatCell(value: unknown) {
  if (value === null || value === undefined) return "—";
  if (typeof value === "object") return JSON.stringify(value);
  return String(value);
}
