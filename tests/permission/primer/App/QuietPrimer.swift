import SwiftUI
import UserNotifications

// The primer before iOS's prompt never says what it asks for: "Only when it counts".
struct QuietPrimer: View {
    var body: some View {
        VStack {
            Text("Only when it counts")
            Text("A few a day at most, each about your limits.")
            Button("Continue") {
                Task { _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert]) }
            }
        }
    }
}
