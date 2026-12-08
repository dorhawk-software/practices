import SwiftUI
import UserNotifications

// Asks again from a settings row whose section header, another view, names notifications.
struct ResumeRow: View {
    var body: some View {
        Button("Continue") {
            // practices-allow permission: the section header names it
            Task { _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert]) }
        }
    }
}
