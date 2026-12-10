import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/theme.dart';
import '../../models/user_model.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import '../../widgets/profile_widgets.dart';
import 'change_password_screen.dart';
import 'edit_profile_screen.dart';

class PersonalDetailsScreen extends StatefulWidget {
  const PersonalDetailsScreen({super.key});

  @override
  State<PersonalDetailsScreen> createState() => _PersonalDetailsScreenState();
}

class _PersonalDetailsScreenState extends State<PersonalDetailsScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      if (mounted) context.read<AuthProvider>().fetchProfile();
    });
  }

  @override
  Widget build(BuildContext context) {
    final auth = context.watch<AuthProvider>();
    final user = auth.user;

    return Scaffold(
      appBar: AppBar(
        backgroundColor: AppColors.bg,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        foregroundColor: AppColors.navy,
        title: const Text(
          'Personal details',
          style: TextStyle(fontWeight: FontWeight.w700, fontSize: 16),
        ),
        actions: [
          if (user != null)
            TextButton.icon(
              onPressed: () => Navigator.of(context).push(
                fadeSlideRoute(EditProfileScreen(user: user)),
              ),
              icon: const Icon(Icons.edit_outlined, size: 16),
              label: const Text(
                'Edit',
                style: TextStyle(fontWeight: FontWeight.w600, fontSize: 13.5),
              ),
              style: TextButton.styleFrom(foregroundColor: AppColors.primary),
            ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.fromLTRB(16, 8, 16, 24),
        children: [
          if (user != null)
            ..._details(user)
          else if (auth.profileError.isNotEmpty)
            _ErrorCard(message: auth.profileError, onRetry: auth.fetchProfile)
          else
            const Padding(
              padding: EdgeInsets.symmetric(vertical: 40),
              child: Center(
                child: CircularProgressIndicator(
                  color: AppColors.primary,
                  strokeWidth: 3,
                ),
              ),
            ),
        ],
      ),
    );
  }

  List<Widget> _details(UserModel user) {
    return [
      const ProfileSectionTitle('Personal'),
      _DetailsCard(
        rows: [
          ProfileInfoRow(
            icon: Icons.badge_outlined,
            label: 'Full name',
            value: orDash(user.name),
          ),
          ProfileInfoRow(
            icon: Icons.mail_outline_rounded,
            label: 'Email',
            value: orDash(user.email),
          ),
          ProfileInfoRow(
            icon: Icons.phone_outlined,
            label: 'Phone number',
            value: orDash(user.phoneNumber),
          ),
          ProfileInfoRow(
            icon: Icons.wc_rounded,
            label: 'Gender',
            value: capitalize(user.gender),
          ),
          ProfileInfoRow(
            icon: Icons.cake_outlined,
            label: 'Date of birth',
            value: orDash(user.dateOfBirth),
          ),
        ],
      ),
      const SizedBox(height: 24),
      const ProfileSectionTitle('Account'),
      _DetailsCard(
        rows: [
          ProfileInfoRow(
            icon: Icons.verified_user_outlined,
            label: 'Role',
            value: capitalize(user.role),
          ),
          if (user.specialization.isNotEmpty)
            ProfileInfoRow(
              icon: Icons.local_hospital_outlined,
              label: 'Specialization',
              value: user.specialization,
            ),
          ProfileInfoRow(
            icon: Icons.shield_outlined,
            label: 'Account status',
            value: user.isActive ? 'Active' : 'Inactive',
            valueColor: user.isActive ? AppColors.teal : AppColors.error,
          ),
        ],
      ),
      const SizedBox(height: 20),
      const ProfileSectionTitle('Security'),
      Container(
        decoration: profileCardDecoration,
        clipBehavior: Clip.antiAlias,
        child: GestureDetector(
          behavior: HitTestBehavior.opaque,
          onTap: () => Navigator.of(context).push(
            fadeSlideRoute(const ChangePasswordScreen()),
          ),
          child: const Padding(
            padding: EdgeInsets.symmetric(horizontal: 14, vertical: 10),
            child: Row(
              children: [
                ProfileIconBox(
                  icon: Icons.lock_outline_rounded,
                  color: AppColors.primary,
                ),
                SizedBox(width: 12),
                Expanded(
                  child: Text(
                    'Change password',
                    style: TextStyle(
                      color: AppColors.navy,
                      fontWeight: FontWeight.w600,
                      fontSize: 13.5,
                    ),
                  ),
                ),
                Icon(
                  Icons.chevron_right_rounded,
                  color: AppColors.muted,
                  size: 20,
                ),
              ],
            ),
          ),
        ),
      ),
    ];
  }
}

class _DetailsCard extends StatelessWidget {
  const _DetailsCard({required this.rows});
  final List<Widget> rows;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
      decoration: profileCardDecoration,
      child: Column(
        children: [
          for (var i = 0; i < rows.length; i++) ...[
            if (i > 0) const ProfileDivider(),
            rows[i],
          ],
        ],
      ),
    );
  }
}

class _ErrorCard extends StatelessWidget {
  const _ErrorCard({required this.message, required this.onRetry});
  final String message;
  final VoidCallback onRetry;

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(20),
      decoration: profileCardDecoration,
      child: Column(
        children: [
          const Icon(Icons.cloud_off_rounded, color: AppColors.muted, size: 36),
          const SizedBox(height: 10),
          Text(
            message,
            textAlign: TextAlign.center,
            style: const TextStyle(color: AppColors.muted, fontSize: 14),
          ),
          const SizedBox(height: 14),
          SizedBox(
            height: 45,
            child: OutlinedButton.icon(
              onPressed: onRetry,
              icon: const Icon(Icons.refresh_rounded, size: 18),
              label: const Text('Retry'),
              style: OutlinedButton.styleFrom(
                foregroundColor: AppColors.primary,
                side: const BorderSide(color: AppColors.primary),
                shape: RoundedRectangleBorder(
                  borderRadius: BorderRadius.circular(16),
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
