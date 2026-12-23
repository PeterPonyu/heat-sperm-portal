import { NotesList } from "@/components/NotesList";
import { PageHeader } from "@/components/PageHeader";
import { SourceList } from "@/components/SourceList";
import { provenanceManifest } from "@/lib/data";

export const metadata = { title: "Figures" };

export default function ProvenancePage() {
  const data = provenanceManifest;
  const counts = data.confidence_counts;
  return (
    <>
      <PageHeader data={data} title="Figures and scripts" />
      {data.data_status === "verified" ? (
        <div className="banner policy" role="status">
          {`The scripts of ${counts?.HIGH ?? 0} of ${data.n_rows ?? data.entries.length} figures are archived.`}
        </div>
      ) : (
        <div className="banner pending" role="status">
          The figure list is not available yet.
        </div>
      )}
      <div className="table-wrap">
        <table className="data">
          <thead>
            <tr>
              <th>Figure</th>
              <th>Script</th>
              <th>Inputs</th>
              <th>Note</th>
            </tr>
          </thead>
          <tbody>
            {data.entries.map((entry) => {
              const script = entry.script ?? entry.script_path ?? null;
              const inputs = entry.input_files ?? entry.input_data_paths ?? [];
              return (
                <tr key={entry.figure_id}>
                  <td className="nowrap">{entry.figure_id}</td>
                  <td>{script ? <code>{script}</code> : "—"}</td>
                  <td>
                    {inputs.length
                      ? inputs.map((name) => (
                          <div key={name}>
                            <code>{name}</code>
                          </div>
                        ))
                      : "—"}
                  </td>
                  <td className="reason-cell">{entry.unresolved_reason ?? "—"}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <NotesList notes={data.notes} />
      <SourceList sources={data.provenance.sources} />
    </>
  );
}
