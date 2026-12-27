# Blood Moon release tracker

The goal is to complete an observing session from camera files to a scientifically useful master and a finished image. A checked box means the feature has shipped in the working tree. Evidence and limits belong in the release file.

| Release | Outcome | Status |
| --- | --- | --- |
| 0.1 | Native Blood editor, processing CLI, FITS and basic stacking | Baseline |
| [0.2](0.2-workspace.md) | A productive editing workspace and predictable exports | In progress |
| [0.3](0.3-develop.md) | Reversible development and astronomical stretches | Planned |
| [0.4–1.0](roadmap.md) | Session management through validated Siril replacement | Planned |

## Release gates

- Run Blood tests, type checking and lint. Exercise the installed app and command line on Apple silicon.
- Check normal and compact window sizes, title bar clearance, keyboard navigation, cancel paths and failed operations.
- Verify exported pixel values, dimensions and metadata in an independent reader. Keep fixtures reproducible and never overwrite source data during verification.
- Record exceptions and deferred work explicitly. Avoid declaring Siril parity based on a demo image.
