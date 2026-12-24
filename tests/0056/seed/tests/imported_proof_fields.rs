//! A constructor's proof field crosses a module boundary as its exporter wrote it.
mod common;
use common::cinch_corpus::source;

/// `fixture/window` exports `Window n`, whose constructor carries `p + 4 <= n` as an
/// erased proof field. A reader in another module matches it and loads 4 bytes at `p`
/// with no test of its own.
#[test]
fn an_imported_proof_field_proves_a_read() {
    let dir = common::project(
        "imported_proof_fields_read",
        &[
            ("Main.cinch", source("imported_proof_fields", "reader")),
            ("fixture/window.cinch", source("imported_proof_fields", "window")),
        ],
    );
    assert_eq!(common::run_executable(&dir, "Main.cinch").unwrap(), 0);
    common::cleanup(&dir);
}

/// The same field does not prove a load 4 bytes further on, and the refusal names the
/// reader's own line, not a position inside the imported scheme.
#[test]
fn an_imported_proof_field_does_not_prove_a_read_past_it() {
    let dir = common::project(
        "imported_proof_fields_past",
        &[
            ("Main.cinch", source("imported_proof_fields", "past")),
            ("fixture/window.cinch", source("imported_proof_fields", "window")),
        ],
    );
    let err = common::check(&dir, "Main.cinch").unwrap_err();
    let refused = err.lines().any(|line| {
        // The seed reports `9:29:`; Stage 3 reports its bundled source's line and names the
        // file's own position as `(in Main.cinch:9:29)`.
        (line.starts_with("9:29:") || line.contains("Main.cinch:9:29)"))
            && line.contains("`h` is evidence of `")
            && line.contains("`, not of `")
    });
    assert!(refused, "expected the read past `h` refused at 9:29\n{err}");
    common::cleanup(&dir);
}
