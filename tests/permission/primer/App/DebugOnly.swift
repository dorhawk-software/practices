import SwiftUI
import UserNotifications

// The marketing demo asks only in a debug build: no one who installs the app sees it.
struct DemoScreen: View {
    var body: some View {
        Text("Only when it counts")
            .task {
                #if DEBUG
                _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert])
                #endif
            }
    }
}
