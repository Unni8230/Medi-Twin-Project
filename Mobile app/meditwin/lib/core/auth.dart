/// Simple in-memory mock auth — no backend.
class AuthStore {
  AuthStore._();
  static final instance = AuthStore._();

  String name = 'Guest';
  String email = '';
  String role = 'patient';
  bool isLoggedIn = false;

  void login({required String email, String? name, String? role}) {
    this.email = email;
    this.name = name?.isNotEmpty == true ? name! : _nameFromEmail(email);
    this.role = (role != null && role.isNotEmpty) ? role.toLowerCase() : 'patient';
    isLoggedIn = true;
  }

  void register({required String name, required String email, String role = 'patient'}) {
    this.name = name;
    this.email = email;
    this.role = role.toLowerCase();
    isLoggedIn = true;
  }

  void logout() {
    name = 'Guest';
    email = '';
    role = 'patient';
    isLoggedIn = false;
  }

  String _nameFromEmail(String e) {
    final part = e.split('@').first;
    if (part.isEmpty) return 'Guest';
    return part[0].toUpperCase() + part.substring(1);
  }
}
