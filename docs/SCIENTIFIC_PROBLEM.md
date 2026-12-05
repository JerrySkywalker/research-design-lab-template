# Optional scientific problem records and figures

Record the question, action, known and unknown quantities, quantity kind, units, shape and coordinate frame. Identify model source and the scope of each claim. Keep analysis, optimization, simulation and formal proof responsibilities distinct. An analysis may be ready while the optimization objective or physical validation remains open.

For each obligation record the exact problem revision, claim and statement, criterion, required evidence kind, scope, assumptions and prerequisites. An independently checked proof, native numerical result, experiment or literature reference discharges only the obligation it supports. A missing original output keeps scope and usability unresolved. An altered necessary assumption reopens affected evidence. Leave unrepresented factors unknown.

Use the [run manifest](../experiments/RUN_EVIDENCE_MANIFEST_TEMPLATE.yaml) to bind native inputs, methods, tools, run attempts, hashes and logical original assets. Verify coverage independently from the claimed graph and tie review to exact inputs. Keep failed attempts and local recovery instructions. For coupled numerical work use the project's reviewed native model and a separate reference computation when practical.

| Figure | Source and interpretation |
| --- | --- |
| Scientific Dependency Graph | Draw provider-to-consumer edges from the declared problem and evidence revision. |
| Design Structure Matrix | Place consumers on rows and providers on columns. Identify feedback groups. |
| Scientific Goal State | Show the observed obligation states, including unknowns and pending review. |
| Pareto & Design Space | Record directions, units, constraints and finite evaluated scope. Distinguish infeasible samples. |
| Revision Impact Graph | Show changed dependencies and affected evidence, with unresolved coverage visible. |

Keep source projections, result identities, renderer version and digests. Record omissions when data is unavailable. The Lab works with Git, Markdown and native models without a figure tool. See [formal mathematics](FORMAL_MATHEMATICS.md) and [integration boundaries](INTEGRATIONS.md).
