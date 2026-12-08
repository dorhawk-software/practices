import CoreLocation
import SwiftUI

// English names the location; the Czech translation dropped it. Spanish has no translation, so it shows the English.
struct LocationPrimer: View {
    let manager = CLLocationManager()
    let shops = 3
    var body: some View {
        VStack {
            Text("Your location, only to find the nearest of \(shops) shops.")
            Button("Continue") { manager.requestWhenInUseAuthorization() }
        }
    }
}
