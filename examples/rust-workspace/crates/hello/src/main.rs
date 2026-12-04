//! Prints a greeting for the name given, or for the world, as many times
//! as asked (`hello Ada 2`), never more than three.
#![forbid(unsafe_code)]

fn main() {
    println!("{}", hello::greetings_for(std::env::args()));
}
