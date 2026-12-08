import UserNotifications

// A model that asks: the primer is a view elsewhere.
enum Permissions {
    static func ask() async {
        _ = try? await UNUserNotificationCenter.current().requestAuthorization(options: [.alert])
    }
}
