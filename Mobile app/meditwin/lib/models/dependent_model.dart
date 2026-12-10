class DependentModel {
  const DependentModel({
    required this.id,
    required this.name,
    required this.email,
    required this.phoneNumber,
    required this.gender,
    required this.dateOfBirth,
    required this.relationship,
    required this.status,
  });

  final String id;
  final String name;
  final String email;
  final String phoneNumber;
  final String gender;
  final String dateOfBirth;
  final String relationship;
  final String status;

  factory DependentModel.fromJson(Map<String, dynamic> json) {
    String text(String key) => (json[key] ?? '').toString();
    return DependentModel(
      id: text('id'),
      name: text('name'),
      email: text('email'),
      phoneNumber: text('phone_number'),
      gender: text('gender'),
      dateOfBirth: text('date_of_birth'),
      relationship: text('relationship'),
      status: text('status'),
    );
  }
}
