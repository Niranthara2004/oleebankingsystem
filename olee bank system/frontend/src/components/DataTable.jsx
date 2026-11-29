export default function DataTable({ caption, columns, rows = [], emptyMessage }) {
  const isEmpty = rows.length === 0;

  return (
    <div className="olee-table-wrap rounded-xl border border-base-300 bg-base-100">
      <table className="table table-sm sm:table-md">
        <caption className="sr-only">{caption}</caption>
        <thead>
          <tr className="border-b border-base-300 bg-base-200 text-xs uppercase tracking-wide text-base-content/70">
            {columns.map((column) => (
              <th key={column} scope="col" className="whitespace-nowrap font-semibold">
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {isEmpty ? (
            <tr>
              <td colSpan={columns.length} className="py-10 text-center text-sm text-base-content/65">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            rows.map((row) => (
              <tr key={row.key} className="align-top">
                {row.cells.map((cell, index) => (
                  <td key={`${row.key}-${index}`} className="max-w-xs break-words sm:max-w-sm">
                    {cell}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
