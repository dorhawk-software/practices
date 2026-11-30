//! Greetings: the smallest crate that passes every check in the kit.
#![forbid(unsafe_code)]

use std::fmt;

/// The most times [`cheer`] repeats a greeting. A number with a name: the
/// reader learns what it means, and changing it changes it everywhere.
pub const MAX_CHEERS: usize = 3;

/// Who is greeted when nobody is named.
pub const NOBODY: &str = "world";

/// What is said to someone. A type of its own: a list of greetings can't
/// be taken for a list of names.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Greeting(String);

impl fmt::Display for Greeting {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(&self.0)
    }
}

/// Greets `name`.
#[must_use]
pub fn greet(name: &str) -> Greeting {
    Greeting(format!("Hello, {name}!"))
}

/// Greets `name` `times` times, but never more than [`MAX_CHEERS`].
#[must_use]
pub fn cheer(name: &str, times: usize) -> Vec<Greeting> {
    (0..times.min(MAX_CHEERS)).map(|_| greet(name)).collect()
}

/// The greeting for a program's arguments: the first one after the
/// program's own name, or [`NOBODY`].
#[must_use]
pub fn greeting_for(mut args: impl Iterator<Item = String>) -> Greeting {
    let name = args.nth(1).unwrap_or_else(|| NOBODY.to_owned());
    greet(&name)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn greets_by_name() {
        assert_eq!(greet("Ada").to_string(), "Hello, Ada!");
    }

    #[test]
    fn cheers_no_more_than_the_limit() {
        assert_eq!(cheer("Ada", 10).len(), MAX_CHEERS);
        assert!(cheer("Ada", 0).is_empty());
    }

    #[test]
    fn greets_the_first_argument_or_the_world() {
        let named = ["hello", "Ada"].map(str::to_owned);
        assert_eq!(greeting_for(named.into_iter()), greet("Ada"));
        let nobody = ["hello"].map(str::to_owned);
        assert_eq!(greeting_for(nobody.into_iter()), greet(NOBODY));
    }
}
