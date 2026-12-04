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

/// Greetings said one after another, a line each.
#[derive(Debug, Clone, PartialEq, Eq)]
pub struct Greetings(Vec<Greeting>);

impl fmt::Display for Greetings {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        let mut said = self.0.iter();
        if let Some(first) = said.next() {
            write!(f, "{first}")?;
        }
        said.try_for_each(|g| write!(f, "\n{g}"))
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

/// What a program says for its arguments: greetings for the first one
/// after the program's own name, or [`NOBODY`], a line each time the second
/// asks for (once when it says nothing, or no number).
#[must_use]
pub fn greetings_for(mut args: impl Iterator<Item = String>) -> Greetings {
    let name = args.nth(1).unwrap_or_else(|| NOBODY.to_owned());
    let times = args.next().and_then(|n| n.parse().ok()).unwrap_or(1);
    Greetings(cheer(&name, times))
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
        assert_eq!(greetings_for(named.into_iter()).to_string(), "Hello, Ada!");
        let nobody = ["hello"].map(str::to_owned);
        assert_eq!(
            greetings_for(nobody.into_iter()).to_string(),
            "Hello, world!"
        );
    }

    #[test]
    fn greets_as_many_times_as_asked() {
        let twice = ["hello", "Ada", "2"].map(str::to_owned);
        assert_eq!(
            greetings_for(twice.into_iter()).to_string(),
            "Hello, Ada!\nHello, Ada!"
        );
        let unreadable = ["hello", "Ada", "many"].map(str::to_owned);
        assert_eq!(
            greetings_for(unreadable.into_iter()).to_string(),
            "Hello, Ada!"
        );
    }
}
