class UserModel {
  const UserModel({
    required this.id,
    required this.name,
    required this.email,
    required this.phoneNumber,
    required this.gender,
    required this.dateOfBirth,
    required this.role,
    required this.specialization,
    required this.isActive,
  });

  final String id;
  final String name;
  final String email;
  final String phoneNumber;
  final String gender;
  final String dateOfBirth;
  final String role;
  final String specialization;
  final bool isActive;

  factory UserModel.fromJson(Map<String, dynamic> json) {
    String text(String key) => (json[key] ?? '').toString();
    return UserModel(
      id: text('id'),
      name: text('name'),
      email: text('email'),
      phoneNumber: text('phone_number'),
      gender: text('gender'),
      dateOfBirth: text('date_of_birth'),
      role: text('role'),
      specialization: text('specialization'),
      isActive: json['is_active'] == true,
    );
  }
}
