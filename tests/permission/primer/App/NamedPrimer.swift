import SwiftUI
import UserNotifications

// The same primer, its title naming the permission in every language the catalog ships.
struct NamedPrimer: View {
    var body: some View {
        VStack {
            Text("Notifications")
            Text("Only when it counts")
            Text("now", comment: "A notification's time, as iOS shows it on a banner")
            Button("Continue") {
                Task { _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert]) }
            }
        }
    }
}
