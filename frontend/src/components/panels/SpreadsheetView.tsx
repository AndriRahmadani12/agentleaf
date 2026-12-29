import type { SpreadsheetContent } from "@/lib/types";

export function SpreadsheetView({ content }: { content: string }) {
  const { sheets } = JSON.parse(content) as SpreadsheetContent;
  return sheets.map((sheet, i) => (
    <section key={i}>
      <h3>{sheet.name}</h3>
      <table>
        <thead>
          <tr>
            {sheet.columns.map((column, c) => (
              <th key={c}>{column}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sheet.rows.map((row, r) => (
            <tr key={r}>
              {row.map((cell, c) => (
                <td key={c}>{cell === null ? "" : String(cell)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  ));
}
