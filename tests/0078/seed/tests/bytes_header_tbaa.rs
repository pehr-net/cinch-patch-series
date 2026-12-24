//! A `Bytes` access's kind check reads the object's header under the
//! header's TBAA tag, distinct from the payload's, so a store into the
//! payload cannot alias it.
mod common;

use common::source_frontend::emit_ir;

/// The body (the lines between `{` and `}`) of the first define whose name
/// holds `unit`: the seed names a runtime wrapper `cinch.runtime.X`, Stage 3
/// `cinch.typed.cinch.runtime.X` with a suffix for its calling form.
fn body_of(ir: &str, unit: &str) -> String {
    let mut lines = ir.lines();
    while let Some(l) = lines.next() {
        if l.starts_with("define ") && l.split('(').next().is_some_and(|head| head.contains(unit)) {
            return lines.take_while(|l| *l != "}").collect::<Vec<_>>().join("\n");
        }
    }
    panic!("{unit}: no body in {ir}")
}

/// The `!tbaa` tags on the header-word loads of every define but those whose name holds
/// `except`: in each define, the loads from a register that define computes as the word before an
/// object (a getelementptr of -8). Registers are local to a define, so each is read in its own.
fn header_load_tags<'a>(ir: &'a str, except: &str) -> Vec<&'a str> {
    let mut tags = Vec::new();
    let mut lines = ir.lines();
    while let Some(l) = lines.next() {
        if !l.starts_with("define ") {
            continue;
        }
        let body: Vec<&str> = lines.by_ref().take_while(|l| *l != "}").collect();
        if l.split('(').next().is_some_and(|head| head.contains(except)) {
            continue;
        }
        let addresses: Vec<&str> = body
            .iter()
            .filter(|l| l.contains("getelementptr") && l.trim_end().ends_with(", i64 -8"))
            .filter_map(|l| l.split_whitespace().next())
            .collect();
        tags.extend(
            body.iter()
                .filter(|l| {
                    l.contains(" load ")
                        && addresses
                            .iter()
                            .any(|a| l.contains(&format!("ptr {a},")) || l.contains(&format!("ptr {a} ")))
                })
                .filter_map(|l| tbaa_of(l)),
        );
    }
    tags
}

/// The `!tbaa` reference on `line`, if it carries one.
fn tbaa_of(line: &str) -> Option<&str> {
    let rest = line.split("!tbaa ").nth(1)?;
    rest.split(|c: char| c == ',' || c.is_whitespace()).next()
}

#[test]
fn a_bytes_store_does_not_alias_its_kind_check() {
    let ir = emit_ir(
        "import data/bytes (len-i64, new, store-le64-at)\n\
         import data/nat (from-i64)\n\
         put: Bytes -> I64 -> Unit\n\
         put b i =\n\
         \x20 let n = len-i64 b in\n\
         \x20 if 0 <= i && 8 <= n && from-i64 i <= from-i64 n - 8 then store-le64-at b i (wrapping-i64-to-u64 7) else ()\n\
         main: Int\n\
         main = let b = new 16 in let _ = put b 0 in 0\n",
    )
    .unwrap_or_else(|error| panic!("emit failed: {error}"));
    let body = body_of(&ir, "cinch.runtime.bytesStoreLe64At");
    // The header is the word before the object: a getelementptr of -8.
    let header_ptr = body
        .lines()
        .find(|l| l.contains("getelementptr") && l.trim_end().ends_with(", i64 -8"))
        .and_then(|l| l.split_whitespace().next())
        .unwrap_or_else(|| panic!("no header address in\n{body}"));
    let header_load = body
        .lines()
        .find(|l| {
            l.contains(" load ")
                && (l.contains(&format!("ptr {header_ptr},")) || l.contains(&format!("ptr {header_ptr} ")))
        })
        .unwrap_or_else(|| panic!("no header load in\n{body}"));
    let store = body
        .lines()
        .find(|l| l.trim_start().starts_with("store i64 ") && l.contains(", align 1"))
        .unwrap_or_else(|| panic!("no payload store in\n{body}"));
    let header_tag = tbaa_of(header_load).unwrap_or_else(|| panic!("an untagged header load: {header_load}\n{body}"));
    let store_tag = tbaa_of(store).unwrap_or_else(|| panic!("an untagged payload store: {store}\n{body}"));
    assert_ne!(header_tag, store_tag, "{body}");
    // Where the module tags its other header-word loads (the reference count's), the kind check
    // uses the same tag: a tag of its own would not alias their stores either. Every Bytes access
    // shares the kind check, so none of their wrappers is read as another header access.
    let others = header_load_tags(&ir, "runtime.bytes");
    assert!(others.is_empty() || others.contains(&header_tag), "{header_tag} is not among {others:?}");
}
