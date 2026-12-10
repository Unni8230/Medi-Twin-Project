import 'package:flutter/material.dart';
import '../../core/auth.dart';
import '../../core/theme.dart';
import '../../support/toast.dart';
import '../../widgets/common.dart';
import '../../widgets/profile_widgets.dart';

class DoctorHomeScreen extends StatelessWidget {
  const DoctorHomeScreen({super.key});

  static const _actions = [
    (Icons.people_outline_rounded, 'My Patients'),
    (Icons.calendar_month_outlined, 'Schedule'),
    (Icons.medication_outlined, 'Prescriptions'),
    (Icons.description_outlined, 'Clinical Notes'),
  ];

  static const _appointments = [
    ('Alan Turing', '10:30 AM', 'Follow-up'),
    ('Grace Hopper', '11:15 AM', 'Consultation'),
    ('Ada Lovelace', '02:00 PM', 'Lab Review'),
  ];

  void _soon(String title) => ToastMessage.successToast('$title coming soon');

  @override
  Widget build(BuildContext context) {
    final name = AuthStore.instance.name;

    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 12, 16, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Row(
                children: [
                  const AppLogo(size: 32, radius: 9),
                  const SizedBox(width: 8),
                  const Text(
                    'MediTwin',
                    style: TextStyle(
                      color: AppColors.navy,
                      fontWeight: FontWeight.w700,
                      fontSize: 16,
                    ),
                  ),
                  const Spacer(),
                  CircleAvatar(
                    radius: 17,
                    backgroundColor: AppColors.mint,
                    child: Text(
                      name.isNotEmpty ? name[0].toUpperCase() : 'D',
                      style: const TextStyle(
                        color: AppColors.primary,
                        fontWeight: FontWeight.w700,
                        fontSize: 14,
                      ),
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              Text(
                'Hello, Dr. $name',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 4),
              Text(
                'Here is your clinical overview for today.',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
              const SizedBox(height: 18),
              const Row(
                children: [
                  Expanded(
                    child: _StatCard(
                      icon: Icons.event_available_outlined,
                      value: '12',
                      label: 'Today',
                    ),
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: _StatCard(
                      icon: Icons.people_outline_rounded,
                      value: '48',
                      label: 'Patients',
                    ),
                  ),
                  SizedBox(width: 10),
                  Expanded(
                    child: _StatCard(
                      icon: Icons.pending_actions_outlined,
                      value: '5',
                      label: 'Pending',
                    ),
                  ),
                ],
              ),
              const SizedBox(height: 22),
              const ProfileSectionTitle('Quick actions'),
              GridView.builder(
                shrinkWrap: true,
                physics: const NeverScrollableScrollPhysics(),
                itemCount: _actions.length,
                gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
                  crossAxisCount: 2,
                  mainAxisSpacing: 10,
                  crossAxisSpacing: 10,
                  childAspectRatio: 1.6,
                ),
                itemBuilder: (_, i) {
                  final a = _actions[i];
                  return GestureDetector(
                    onTap: () => _soon(a.$2),
                    child: Container(
                      padding: const EdgeInsets.all(12),
                      decoration: profileCardDecoration,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          ProfileIconBox(icon: a.$1, color: AppColors.primary),
                          const Spacer(),
                          Text(
                            a.$2,
                            style: const TextStyle(
                              color: AppColors.navy,
                              fontWeight: FontWeight.w600,
                              fontSize: 13,
                            ),
                          ),
                        ],
                      ),
                    ),
                  );
                },
              ),
              const SizedBox(height: 22),
              const ProfileSectionTitle('Upcoming appointments'),
              Container(
                decoration: profileCardDecoration,
                child: Column(
                  children: [
                    for (var i = 0; i < _appointments.length; i++) ...[
                      if (i > 0) const ProfileDivider(indent: 60),
                      GestureDetector(
                        behavior: HitTestBehavior.opaque,
                        onTap: () => _soon('Appointment details'),
                        child: Padding(
                          padding: const EdgeInsets.symmetric(
                            horizontal: 14,
                            vertical: 11,
                          ),
                          child: Row(
                            children: [
                              CircleAvatar(
                                radius: 18,
                                backgroundColor: AppColors.mint,
                                child: Text(
                                  _appointments[i].$1[0],
                                  style: const TextStyle(
                                    color: AppColors.primary,
                                    fontWeight: FontWeight.w700,
                                    fontSize: 13.5,
                                  ),
                                ),
                              ),
                              const SizedBox(width: 12),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      _appointments[i].$1,
                                      style: const TextStyle(
                                        color: AppColors.navy,
                                        fontWeight: FontWeight.w600,
                                        fontSize: 13.5,
                                      ),
                                    ),
                                    const SizedBox(height: 2),
                                    Text(
                                      _appointments[i].$3,
                                      style: const TextStyle(
                                        color: AppColors.muted,
                                        fontSize: 12,
                                      ),
                                    ),
                                  ],
                                ),
                              ),
                              Text(
                                _appointments[i].$2,
                                style: const TextStyle(
                                  color: AppColors.primary,
                                  fontWeight: FontWeight.w600,
                                  fontSize: 12.5,
                                ),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _StatCard extends StatelessWidget {
  const _StatCard({
    required this.icon,
    required this.value,
    required this.label,
  });
  final IconData icon;
  final String value;
  final String label;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 12),
      decoration: profileCardDecoration,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Icon(icon, color: AppColors.primary, size: 18),
          const SizedBox(height: 8),
          Text(
            value,
            style: const TextStyle(
              color: AppColors.navy,
              fontWeight: FontWeight.w700,
              fontSize: 18,
            ),
          ),
          Text(
            label,
            style: const TextStyle(color: AppColors.muted, fontSize: 11.5),
          ),
        ],
      ),
    );
  }
}
