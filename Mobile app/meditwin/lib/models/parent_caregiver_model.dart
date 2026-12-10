class ParentCaregiverModel {
  const ParentCaregiverModel({
    required this.id,
    required this.name,
    required this.relationship,
  });

  final String id;
  final String name;
  final String relationship;

  factory ParentCaregiverModel.fromJson(Map<String, dynamic> json) {
    String text(String key) => (json[key] ?? '').toString();
    return ParentCaregiverModel(
      id: text('id'),
      name: text('name'),
      relationship: text('relationship'),
    );
  }
}
