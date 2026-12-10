import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/auth.dart';
import '../../core/theme.dart';
import '../../models/user_model.dart';
import '../../provider/auth_provider.dart';
import '../../support/toast.dart';
import '../../widgets/common.dart';
import '../../widgets/logout_sheet.dart';
import '../../widgets/profile_widgets.dart';
import 'caregiver/caregiver_screen.dart';
import 'caregiver/my_caregivers_screen.dart';
import 'personal_details_screen.dart';

class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) context.read<AuthProvider>().fetchProfile();
    });
  }

  void _soon(String title) => ToastMessage.successToast('$title coming soon');

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user;
    final name = user?.name.isNotEmpty == true
        ? user!.name
        : AuthStore.instance.name;
    final email = user?.email.isNotEmpty == true
        ? user!.email
        : AuthStore.instance.email;

    return SingleChildScrollView(child: _content(user, name, email));
  }

  Widget _content(UserModel? user, String name, String email) {
    return Column(
      children: [
        _Header(name: name, email: email, role: user?.role ?? 'patient'),
        Padding(
          padding: const EdgeInsets.fromLTRB(16, 20, 16, 24),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const ProfileSectionTitle('Account'),
              _MenuCard(
                items: [
                  _MenuItem(
                    icon: Icons.person_outline_rounded,
                    title: 'Personal information',
                    onTap: () => Navigator.of(
                      context,
                    ).push(fadeSlideRoute(const PersonalDetailsScreen())),
                  ),
                  _MenuItem(
                    icon: Icons.people_outline_rounded,
                    title: 'Caregiver',
                    onTap: () => Navigator.of(
                      context,
                    ).push(fadeSlideRoute(const CaregiverScreen())),
                  ),
                  _MenuItem(
                    icon: Icons.supervisor_account_outlined,
                    title: 'My caregivers',
                    onTap: () => Navigator.of(
                      context,
                    ).push(fadeSlideRoute(const MyCaregiversScreen())),
                  ),
                  _MenuItem(
                    icon: Icons.folder_outlined,
                    title: 'Medical records',
                    onTap: () => _soon('Medical records'),
                  ),
                  _MenuItem(
                    icon: Icons.favorite_outline_rounded,
                    title: 'Health profile',
                    onTap: () => _soon('Health profile'),
                  ),
                ],
              ),
              const SizedBox(height: 24),
              const ProfileSectionTitle('Preferences'),
              _MenuCard(
                items: [
                  _MenuItem(
                    icon: Icons.notifications_none_rounded,
                    title: 'Notifications',
                    onTap: () => _soon('Notifications'),
                  ),
                  _MenuItem(
                    icon: Icons.lock_outline_rounded,
                    title: 'Privacy & security',
                    onTap: () => _soon('Privacy & security'),
                  ),
                ],
              ),
              const SizedBox(height: 24),
              const ProfileSectionTitle('Support'),
              _MenuCard(
                items: [
                  _MenuItem(
                    icon: Icons.help_outline_rounded,
                    title: 'Help & support',
                    onTap: () => _soon('Help & support'),
                  ),
                  _MenuItem(
                    icon: Icons.info_outline_rounded,
                    title: 'About MediTwin',
                    onTap: () => _soon('About'),
                  ),
                ],
              ),
              const SizedBox(height: 24),
              _MenuCard(
                items: [
                  _MenuItem(
                    icon: Icons.logout_rounded,
                    title: 'Logout',
                    danger: true,
                    showArrow: false,
                    onTap: () => confirmLogout(context),
                  ),
                ],
              ),
              const SizedBox(height: 20),
              const Center(
                child: Text(
                  'MediTwin v1.0.0',
                  style: TextStyle(color: AppColors.muted, fontSize: 12),
                ),
              ),
            ],
          ),
        ),
      ],
    );
  }
}

class _Header extends StatelessWidget {
  const _Header({required this.name, required this.email, required this.role});
  final String name;
  final String email;
  final String role;

  @override
  Widget build(BuildContext context) {
    final top = MediaQuery.paddingOf(context).top;
    return Container(
      width: double.infinity,
      padding: EdgeInsets.fromLTRB(16, top + 12, 16, 22),
      decoration: const BoxDecoration(
        color: AppColors.primary,
        borderRadius: BorderRadius.vertical(bottom: Radius.circular(24)),
      ),
      child: Stack(
        clipBehavior: Clip.none,
        children: [
          Positioned(
            top: -40,
            right: -50,
            child: _Circle(size: 120, alpha: 0.08),
          ),
          Positioned(
            bottom: -30,
            left: -50,
            child: _Circle(size: 96, alpha: 0.06),
          ),
          Column(
            children: [
              const Align(
                alignment: Alignment.centerLeft,
                child: Text(
                  'Profile',
                  style: TextStyle(
                    color: Colors.white,
                    fontWeight: FontWeight.w700,
                    fontSize: 17,
                  ),
                ),
              ),
              const SizedBox(height: 14),
              Container(
                padding: const EdgeInsets.all(3),
                decoration: BoxDecoration(
                  shape: BoxShape.circle,
                  border: Border.all(
                    color: Colors.white.withValues(alpha: 0.5),
                    width: 1.8,
                  ),
                ),
                child: CircleAvatar(
                  radius: 34,
                  backgroundColor: Colors.white,
                  child: Text(
                    name.isNotEmpty ? name[0].toUpperCase() : '?',
                    style: const TextStyle(
                      color: AppColors.primary,
                      fontWeight: FontWeight.w800,
                      fontSize: 28,
                    ),
                  ),
                ),
              ),
              const SizedBox(height: 10),
              Text(
                name,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: const TextStyle(
                  color: Colors.white,
                  fontWeight: FontWeight.w700,
                  fontSize: 18,
                ),
              ),
              if (email.isNotEmpty) ...[
                const SizedBox(height: 2),
                Text(
                  email,
                  maxLines: 1,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(
                    color: Colors.white.withValues(alpha: 0.85),
                    fontSize: 12.5,
                  ),
                ),
              ],
              const SizedBox(height: 10),
              Container(
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 4,
                ),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.18),
                  borderRadius: BorderRadius.circular(16),
                ),
                child: Row(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const Icon(
                      Icons.verified_user_outlined,
                      color: Colors.white,
                      size: 14,
                    ),
                    const SizedBox(width: 5),
                    Text(
                      capitalize(role),
                      style: const TextStyle(
                        color: Colors.white,
                        fontWeight: FontWeight.w600,
                        fontSize: 12,
                      ),
                    ),
                  ],
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}

class _Circle extends StatelessWidget {
  const _Circle({required this.size, required this.alpha});
  final double size;
  final double alpha;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: size,
      height: size,
      decoration: BoxDecoration(
        shape: BoxShape.circle,
        color: Colors.white.withValues(alpha: alpha),
      ),
    );
  }
}

class _MenuItem {
  const _MenuItem({
    required this.icon,
    required this.title,
    required this.onTap,
    this.danger = false,
    this.showArrow = true,
  });
  final IconData icon;
  final String title;
  final VoidCallback onTap;
  final bool danger;
  final bool showArrow;
}

class _MenuCard extends StatelessWidget {
  const _MenuCard({required this.items});
  final List<_MenuItem> items;

  @override
  Widget build(BuildContext context) {
    return Container(
      decoration: profileCardDecoration,
      clipBehavior: Clip.antiAlias,
      child: Column(
        children: [
          for (var i = 0; i < items.length; i++) ...[
            if (i > 0) const ProfileDivider(indent: 60),
            _MenuTile(item: items[i]),
          ],
        ],
      ),
    );
  }
}

class _MenuTile extends StatelessWidget {
  const _MenuTile({required this.item});
  final _MenuItem item;

  @override
  Widget build(BuildContext context) {
    return GestureDetector(
      behavior: HitTestBehavior.opaque,
      onTap: item.onTap,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 10),
        child: Row(
          children: [
            ProfileIconBox(icon: item.icon, color: AppColors.primary),
            const SizedBox(width: 12),
            Expanded(
              child: Text(
                item.title,
                style: TextStyle(
                  color: item.danger ? AppColors.error : AppColors.navy,
                  fontWeight: FontWeight.w600,
                  fontSize: 13.5,
                ),
              ),
            ),
            if (item.showArrow)
              const Icon(
                Icons.chevron_right_rounded,
                color: AppColors.muted,
                size: 20,
              ),
          ],
        ),
      ),
    );
  }
}
