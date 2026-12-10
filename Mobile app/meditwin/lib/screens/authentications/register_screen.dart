import 'package:flutter/cupertino.dart' show CupertinoPicker;
import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../../core/auth.dart';
import '../../core/theme.dart';
import '../../provider/auth_provider.dart';
import '../../widgets/common.dart';
import '../../widgets/success_sheet.dart';
import '../patient/patient_appnav.dart';

class _Country {
  const _Country(this.flag, this.name, this.code);
  final String flag, name, code;
}

const _countries = [
  _Country('🇮🇳', 'India', '+91'),
  _Country('🇺🇸', 'United States', '+1'),
  _Country('🇬🇧', 'United Kingdom', '+44'),
  _Country('🇦🇪', 'UAE', '+971'),
  _Country('🇦🇺', 'Australia', '+61'),
  _Country('🇨🇦', 'Canada', '+1'),
  _Country('🇩🇪', 'Germany', '+49'),
  _Country('🇸🇬', 'Singapore', '+65'),
];

const _genders = ['Male', 'Female', 'Other'];

class RegisterScreen extends StatefulWidget {
  const RegisterScreen({super.key});

  @override
  State<RegisterScreen> createState() => _RegisterScreenState();
}

class _RegisterScreenState extends State<RegisterScreen> {
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _phone = TextEditingController();
  final _password = TextEditingController();
  final _confirm = TextEditingController();

  String? _gender = 'Male';
  _Country _country = _countries.first;
  DateTime? _dob;
  bool _obscure = true;
  bool _obscure2 = true;
  bool _terms = false;
  bool _loading = false;

  String? _nameErr, _emailErr, _genderErr, _phoneErr, _dobErr, _passErr, _confirmErr;

  @override
  void dispose() {
    _name.dispose();
    _email.dispose();
    _phone.dispose();
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  int get _strength {
    final p = _password.text;
    if (p.isEmpty) return 0;
    var s = 0;
    if (p.length >= 8) s++;
    if (RegExp(r'[A-Z]').hasMatch(p)) s++;
    if (RegExp(r'[0-9]').hasMatch(p)) s++;
    if (RegExp(r'[!@#\$%^&*(),.?":{}|<>]').hasMatch(p)) s++;
    if (s <= 1) return 1;
    if (s == 2) return 2;
    return 3;
  }

  String get _strengthLabel =>
      ['', 'Weak', 'Medium', 'Strong'][_strength];

  Color get _strengthColor => [
        Colors.transparent,
        AppColors.error,
        Colors.orange,
        AppColors.teal,
      ][_strength];

  bool get _isValid {
    final e = _email.text.trim();
    return _name.text.trim().length >= 2 &&
        RegExp(r'^[\w.\-+]+@[\w.\-]+\.\w+$').hasMatch(e) &&
        _gender != null &&
        _phone.text.trim().length >= 7 &&
        _dob != null &&
        _password.text.length >= 8 &&
        _confirm.text == _password.text &&
        _terms;
  }

  void _validateAll() {
    final e = _email.text.trim();
    setState(() {
      _nameErr = _name.text.trim().isEmpty
          ? 'Full name is required'
          : _name.text.trim().length < 2
              ? 'Enter at least 2 characters'
              : null;
      _emailErr = e.isEmpty
          ? 'Email is required'
          : !RegExp(r'^[\w.\-+]+@[\w.\-]+\.\w+$').hasMatch(e)
              ? 'Enter a valid email'
              : null;
      _genderErr = _gender == null ? 'Select a gender' : null;
      _phoneErr = _phone.text.trim().isEmpty
          ? 'Phone number is required'
          : _phone.text.trim().length < 7
              ? 'Enter a valid phone number'
              : null;
      _dobErr = _dob == null ? 'Date of birth is required' : null;
      _passErr = _password.text.isEmpty
          ? 'Password is required'
          : _password.text.length < 8
              ? 'At least 8 characters'
              : null;
      _confirmErr = _confirm.text.isEmpty
          ? 'Confirm your password'
          : _confirm.text != _password.text
              ? 'Passwords do not match'
              : null;
    });
  }

  void _validateField(String field) {
    setState(() {
      switch (field) {
        case 'name':
          _nameErr = _name.text.trim().isEmpty
              ? null
              : _name.text.trim().length < 2
                  ? 'Enter at least 2 characters'
                  : null;
        case 'email':
          final e = _email.text.trim();
          _emailErr = e.isEmpty
              ? null
              : !RegExp(r'^[\w.\-+]+@[\w.\-]+\.\w+$').hasMatch(e)
                  ? 'Enter a valid email'
                  : null;
        case 'phone':
          _phoneErr = _phone.text.trim().isEmpty
              ? null
              : _phone.text.trim().length < 7
                  ? 'Enter a valid phone number'
                  : null;
        case 'password':
          _passErr = _password.text.isEmpty
              ? null
              : _password.text.length < 8
                  ? 'At least 8 characters'
                  : null;
          if (_confirm.text.isNotEmpty) {
            _confirmErr = _confirm.text != _password.text
                ? 'Passwords do not match'
                : null;
          }
        case 'confirm':
          _confirmErr = _confirm.text.isEmpty
              ? null
              : _confirm.text != _password.text
                  ? 'Passwords do not match'
                  : null;
      }
    });
  }

  Future<void> _pickDob() async {
    FocusManager.instance.primaryFocus?.unfocus();
    await Future<void>.delayed(const Duration(milliseconds: 50));
    if (!mounted) return;

    final now = DateTime.now();
    final picked = await showModalBottomSheet<DateTime>(
      context: context,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (_) => _DobPickerSheet(
        initial: _dob ?? DateTime(now.year - 25, now.month, now.day),
        minYear: 1920,
        maxDate: now,
      ),
    );
    if (!mounted) return;
    if (picked != null) {
      setState(() {
        _dob = picked;
        _dobErr = null;
      });
    }
  }

  Future<void> _pickCountry() async {
    FocusManager.instance.primaryFocus?.unfocus();
    await Future<void>.delayed(const Duration(milliseconds: 50));
    if (!mounted) return;

    final selected = await showModalBottomSheet<_Country>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (_) => const _CountryPickerSheet(),
    );
    if (!mounted) return;
    if (selected != null) setState(() => _country = selected);
  }

  Future<void> _submit() async {
    _validateAll();
    if (!_isValid || _dob == null) return;
    final dob =
        '${_dob!.day.toString().padLeft(2, '0')}/'
        '${_dob!.month.toString().padLeft(2, '0')}/'
        '${_dob!.year}';
    final auth = context.read<AuthProvider>();
    setState(() => _loading = true);
    final ok = await auth.signUp({
      'name': _name.text.trim(),
      'email': _email.text.trim(),
      'password': _password.text,
      'phone_number': '${_country.code}${_phone.text.trim()}',
      'gender': _gender!.toLowerCase(),
      'date_of_birth': dob,
      'role': 'patient',
    });
    if (!mounted) return;
    setState(() => _loading = false);
    if (!ok) return;
    AuthStore.instance.register(
      name: _name.text.trim(),
      email: _email.text.trim(),
    );
    await showSuccessSheet(
      context,
      title: 'Account created',
      message: 'Welcome to MediTwin, ${_name.text.trim()}!',
    );
    if (!mounted) return;
    Navigator.of(context).pushReplacement(fadeSlideRoute(const PatientAppNav()));
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(16, 24, 16, 24),
          keyboardDismissBehavior: ScrollViewKeyboardDismissBehavior.onDrag,
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                'Create Account',
                style: Theme.of(context).textTheme.headlineMedium,
              ),
              const SizedBox(height: 8),
              Text(
                'Join MediTwin and meet your digital health twin',
                style: Theme.of(context).textTheme.bodyMedium,
              ),
                    const SizedBox(height: 32),
                    AppTextField(
                      controller: _name,
                      label: 'Full Name',
                      hint: 'Enter your full name',
                      icon: Icons.person_outline_rounded,
                      textInputAction: TextInputAction.next,
                      errorText: _nameErr,
                      onChanged: (_) => _validateField('name'),
                    ),
                    const SizedBox(height: 14),
                    AppTextField(
                      controller: _email,
                      label: 'Email',
                      hint: 'Enter your email',
                      icon: Icons.mail_outline_rounded,
                      keyboardType: TextInputType.emailAddress,
                      textInputAction: TextInputAction.next,
                      errorText: _emailErr,
                      onChanged: (_) => _validateField('email'),
                    ),
                    const SizedBox(height: 14),
                    // Gender
                    const FieldLabel('Gender'),
                    const SizedBox(height: 4),
                    Row(
                      children: _genders.map((g) {
                        final selected = _gender == g;
                        return Expanded(
                          child: GestureDetector(
                            onTap: () {
                              setState(() {
                                _gender = g;
                                _genderErr = null;
                              });
                            },
                            behavior: HitTestBehavior.opaque,
                            child: Padding(
                              padding: const EdgeInsets.symmetric(vertical: 8),
                              child: Row(
                                children: [
                                  AnimatedContainer(
                                    duration: const Duration(milliseconds: 150),
                                    width: 20,
                                    height: 20,
                                    padding: const EdgeInsets.all(4),
                                    decoration: BoxDecoration(
                                      shape: BoxShape.circle,
                                      border: Border.all(
                                        color: selected
                                            ? AppColors.primary
                                            : const Color(0xFFC5D0DC),
                                        width: 2,
                                      ),
                                    ),
                                    child: AnimatedContainer(
                                      duration:
                                          const Duration(milliseconds: 150),
                                      decoration: BoxDecoration(
                                        shape: BoxShape.circle,
                                        color: selected
                                            ? AppColors.primary
                                            : Colors.transparent,
                                      ),
                                    ),
                                  ),
                                  const SizedBox(width: 8),
                                  Flexible(
                                    child: Text(
                                      g,
                                      style: TextStyle(
                                        color: selected
                                            ? AppColors.navy
                                            : AppColors.muted,
                                        fontWeight: FontWeight.w600,
                                        fontSize: 13,
                                      ),
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        );
                      }).toList(),
                    ),
                    if (_genderErr != null)
                      Padding(
                        padding: const EdgeInsets.only(top: 2, left: 4),
                        child: Text(
                          _genderErr!,
                          style: const TextStyle(
                            color: AppColors.error,
                            fontSize: 12,
                          ),
                        ),
                      ),
                    const SizedBox(height: 14),
                    // Phone
                    AppTextField(
                      controller: _phone,
                      label: 'Phone Number',
                      hint: 'Enter phone number',
                      keyboardType: TextInputType.phone,
                      errorText: _phoneErr,
                      onChanged: (_) => _validateField('phone'),
                      prefix: GestureDetector(
                        onTap: _pickCountry,
                        behavior: HitTestBehavior.opaque,
                        child: Padding(
                          padding: const EdgeInsets.only(left: 12, right: 8),
                          child: Row(
                            mainAxisSize: MainAxisSize.min,
                            children: [
                              Text(
                                _country.flag,
                                style: const TextStyle(fontSize: 18),
                              ),
                              const SizedBox(width: 6),
                              Text(
                                _country.code,
                                style: const TextStyle(
                                  color: AppColors.navy,
                                  fontWeight: FontWeight.w600,
                                  fontSize: 14,
                                ),
                              ),
                              const Icon(
                                Icons.expand_more,
                                size: 18,
                                color: AppColors.muted,
                              ),
                              Container(
                                width: 1,
                                height: 20,
                                margin: const EdgeInsets.only(left: 8),
                                color: const Color(0xFFD0D8E2),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                    const SizedBox(height: 14),
                    // DOB
                    const FieldLabel('Date of Birth'),
                    const SizedBox(height: 8),
                    GestureDetector(
                      onTap: _pickDob,
                      behavior: HitTestBehavior.opaque,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Container(
                            height: 45,
                            padding: const EdgeInsets.symmetric(horizontal: 14),
                            decoration: BoxDecoration(
                              color: AppColors.field,
                              borderRadius: BorderRadius.circular(16),
                              border: Border.all(
                                color: _dobErr != null
                                    ? AppColors.error
                                    : Colors.transparent,
                                width: _dobErr != null ? 1.5 : 0,
                              ),
                            ),
                            child: Row(
                              children: [
                                const Icon(
                                  Icons.calendar_today_outlined,
                                  size: 20,
                                  color: AppColors.muted,
                                ),
                                const SizedBox(width: 12),
                                Text(
                                  _dob == null
                                      ? 'Select date'
                                      : '${_dob!.day.toString().padLeft(2, '0')}/'
                                          '${_dob!.month.toString().padLeft(2, '0')}/'
                                          '${_dob!.year}',
                                  style: TextStyle(
                                    color: _dob == null
                                        ? AppColors.muted
                                        : AppColors.navy,
                                    fontSize: 15,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          if (_dobErr != null)
                            Padding(
                              padding: const EdgeInsets.only(top: 6, left: 12),
                              child: Text(
                                _dobErr!,
                                style: const TextStyle(
                                  color: AppColors.error,
                                  fontSize: 12,
                                ),
                              ),
                            ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 14),
                    AppTextField(
                      controller: _password,
                      label: 'Password',
                      hint: 'Enter password',
                      icon: Icons.lock_outline_rounded,
                      obscure: _obscure,
                      onToggleObscure: () => setState(() => _obscure = !_obscure),
                      errorText: _passErr,
                      onChanged: (_) => _validateField('password'),
                    ),
                    if (_password.text.isNotEmpty) ...[
                      const SizedBox(height: 10),
                      Row(
                        children: List.generate(3, (i) {
                          return Expanded(
                            child: Container(
                              height: 4,
                              margin: EdgeInsets.only(right: i < 2 ? 6 : 0),
                              decoration: BoxDecoration(
                                color: _strength > i
                                    ? _strengthColor
                                    : const Color(0xFFD8E0EA),
                                borderRadius: BorderRadius.circular(2),
                              ),
                            ),
                          );
                        }),
                      ),
                      const SizedBox(height: 6),
                      Text(
                        _strengthLabel,
                        style: TextStyle(
                          color: _strengthColor,
                          fontSize: 12,
                          fontWeight: FontWeight.w600,
                        ),
                      ),
                    ],
                    const SizedBox(height: 14),
                    AppTextField(
                      controller: _confirm,
                      label: 'Confirm Password',
                      hint: 'Re-enter password',
                      icon: Icons.lock_outline_rounded,
                      obscure: _obscure2,
                      onToggleObscure: () => setState(() => _obscure2 = !_obscure2),
                      errorText: _confirmErr,
                      onChanged: (_) => _validateField('confirm'),
                    ),
                    const SizedBox(height: 16),
                    GestureDetector(
                      onTap: () => setState(() => _terms = !_terms),
                      behavior: HitTestBehavior.opaque,
                      child: Row(
                        crossAxisAlignment: CrossAxisAlignment.center,
                        children: [
                          AnimatedContainer(
                            duration: const Duration(milliseconds: 150),
                            width: 20,
                            height: 20,
                            alignment: Alignment.center,
                            decoration: BoxDecoration(
                              color: _terms
                                  ? AppColors.primary
                                  : Colors.transparent,
                              borderRadius: BorderRadius.circular(6),
                              border: Border.all(
                                color: _terms
                                    ? AppColors.primary
                                    : const Color(0xFFC5D0DC),
                                width: 2,
                              ),
                            ),
                            child: _terms
                                ? const Icon(
                                    Icons.check,
                                    size: 14,
                                    color: Colors.white,
                                  )
                                : null,
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: Text.rich(
                              TextSpan(
                                style: Theme.of(context)
                                    .textTheme
                                    .bodySmall
                                    ?.copyWith(height: 1.35),
                                children: const [
                                  TextSpan(text: 'I agree to the '),
                                  TextSpan(
                                    text: 'Terms',
                                    style: TextStyle(
                                      color: AppColors.primary,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                  TextSpan(text: ' and '),
                                  TextSpan(
                                    text: 'Privacy Policy',
                                    style: TextStyle(
                                      color: AppColors.primary,
                                      fontWeight: FontWeight.w600,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ],
                      ),
                    ),
                    const SizedBox(height: 24),
                    GradientButton(
                      label: 'Create Account',
                      loading: _loading,
                      enabled: _isValid,
                      onPressed: _isValid ? _submit : null,
                    ),
                    const SizedBox(height: 24),
                    Center(
                      child: Wrap(
                        crossAxisAlignment: WrapCrossAlignment.center,
                        children: [
                          Text(
                            'Already have an account? ',
                            style: Theme.of(context).textTheme.bodyMedium,
                          ),
                          GestureDetector(
                            onTap: () => Navigator.pop(context),
                            child: const Text(
                              'Login',
                              style: TextStyle(
                                color: AppColors.primary,
                                fontWeight: FontWeight.w700,
                                fontSize: 14,
                              ),
                            ),
                          ),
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

class _DobPickerSheet extends StatefulWidget {
  const _DobPickerSheet({
    required this.initial,
    required this.minYear,
    required this.maxDate,
  });

  final DateTime initial;
  final int minYear;
  final DateTime maxDate;

  @override
  State<_DobPickerSheet> createState() => _DobPickerSheetState();
}

class _DobPickerSheetState extends State<_DobPickerSheet> {
  static const _months = [
    'January', 'February', 'March', 'April', 'May', 'June',
    'July', 'August', 'September', 'October', 'November', 'December',
  ];

  late int _day = widget.initial.day;
  late int _month = widget.initial.month;
  late int _year = widget.initial.year;

  late final FixedExtentScrollController _dayCtrl =
      FixedExtentScrollController(initialItem: _day - 1);
  late final FixedExtentScrollController _monthCtrl =
      FixedExtentScrollController(initialItem: _month - 1);
  late final FixedExtentScrollController _yearCtrl =
      FixedExtentScrollController(initialItem: _year - widget.minYear);

  int get _yearCount => widget.maxDate.year - widget.minYear + 1;

  int get _maxMonth =>
      _year == widget.maxDate.year ? widget.maxDate.month : 12;

  int get _maxDay {
    final days = DateUtils.getDaysInMonth(_year, _month);
    if (_year == widget.maxDate.year && _month == widget.maxDate.month) {
      return widget.maxDate.day < days ? widget.maxDate.day : days;
    }
    return days;
  }

  @override
  void dispose() {
    _dayCtrl.dispose();
    _monthCtrl.dispose();
    _yearCtrl.dispose();
    super.dispose();
  }

  void _clamp() {
    if (_month > _maxMonth) {
      _month = _maxMonth;
      _monthCtrl.jumpToItem(_month - 1);
    }
    if (_day > _maxDay) {
      _day = _maxDay;
      _dayCtrl.jumpToItem(_day - 1);
    }
  }

  Widget _wheel({
    required FixedExtentScrollController controller,
    required int count,
    required String Function(int) label,
    required ValueChanged<int> onChanged,
    int flex = 1,
  }) {
    return Expanded(
      flex: flex,
      child: CupertinoPicker.builder(
        scrollController: controller,
        itemExtent: 40,
        selectionOverlay: const SizedBox.shrink(),
        onSelectedItemChanged: onChanged,
        childCount: count,
        itemBuilder: (_, i) => Center(
          child: Text(
            label(i),
            style: const TextStyle(
              fontSize: 17,
              fontWeight: FontWeight.w600,
              color: AppColors.navy,
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.fromLTRB(24, 12, 24, 28),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          Container(
            width: 40,
            height: 4,
            decoration: BoxDecoration(
              color: const Color(0xFFD8E0EA),
              borderRadius: BorderRadius.circular(2),
            ),
          ),
          const SizedBox(height: 16),
          const Text(
            'Select date of birth',
              style: TextStyle(
              fontWeight: FontWeight.w700,
              fontSize: 18,
              color: AppColors.navy,
            ),
          ),
          const SizedBox(height: 12),
          SizedBox(
            height: 200,
            child: Stack(
              alignment: Alignment.center,
              children: [
                Container(
                  height: 40,
                  decoration: BoxDecoration(
                    color: const Color(0xFFF1F5F9),
                    borderRadius: BorderRadius.circular(12),
                  ),
                ),
                Row(
                  children: [
                    _wheel(
                      controller: _dayCtrl,
                      count: _maxDay,
                      label: (i) => (i + 1).toString().padLeft(2, '0'),
                      onChanged: (i) => setState(() => _day = i + 1),
                    ),
                    _wheel(
                      controller: _monthCtrl,
                      count: _maxMonth,
                      flex: 2,
                      label: (i) => _months[i],
                      onChanged: (i) => setState(() {
                        _month = i + 1;
                        _clamp();
                      }),
                    ),
                    _wheel(
                      controller: _yearCtrl,
                      count: _yearCount,
                      label: (i) => '${widget.minYear + i}',
                      onChanged: (i) => setState(() {
                        _year = widget.minYear + i;
                        _clamp();
                      }),
                    ),
                  ],
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          GradientButton(
            label: 'Confirm',
            onPressed: () =>
                Navigator.pop(context, DateTime(_year, _month, _day)),
          ),
        ],
      ),
    );
  }
}

class _CountryPickerSheet extends StatefulWidget {
  const _CountryPickerSheet();

  @override
  State<_CountryPickerSheet> createState() => _CountryPickerSheetState();
}

class _CountryPickerSheetState extends State<_CountryPickerSheet> {
  final _search = TextEditingController();
  late List<_Country> _list = List<_Country>.from(_countries);

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  void _filter(String v) {
    setState(() {
      _list = _countries
          .where((c) =>
              c.name.toLowerCase().contains(v.toLowerCase()) ||
              c.code.contains(v))
          .toList();
    });
  }

  @override
  Widget build(BuildContext context) {
    final h = MediaQuery.sizeOf(context).height;
    final kb = MediaQuery.viewInsetsOf(context).bottom;

    return Padding(
      padding: EdgeInsets.only(bottom: kb),
      child: SizedBox(
        height: h * 0.65,
        child: Padding(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 16),
          child: Column(
            children: [
              Container(
                width: 40,
                height: 4,
                decoration: BoxDecoration(
                  color: const Color(0xFFD8E0EA),
                  borderRadius: BorderRadius.circular(2),
                ),
              ),
              const SizedBox(height: 16),
              const Text(
                'Select country',
                style: TextStyle(
                  fontWeight: FontWeight.w700,
                  fontSize: 18,
                  color: AppColors.navy,
                ),
              ),
              const SizedBox(height: 12),
              TextField(
                controller: _search,
                decoration: const InputDecoration(
                  hintText: 'Search country',
                  prefixIcon: Icon(Icons.search, size: 20),
                ),
                onChanged: _filter,
              ),
              const SizedBox(height: 8),
              Expanded(
                child: ListView.builder(
                  itemCount: _list.length,
                  itemBuilder: (_, i) {
                    final c = _list[i];
                    return GestureDetector(
                      behavior: HitTestBehavior.opaque,
                      onTap: () => Navigator.pop(context, c),
                      child: Padding(
                        padding: const EdgeInsets.symmetric(
                          vertical: 12,
                          horizontal: 4,
                        ),
                        child: Row(
                          children: [
                            Text(c.flag, style: const TextStyle(fontSize: 22)),
                            const SizedBox(width: 12),
                            Expanded(
                              child: Text(
                                c.name,
                                style: const TextStyle(
                                  color: AppColors.navy,
                                  fontSize: 15,
                                  fontWeight: FontWeight.w500,
                                ),
                              ),
                            ),
                            Text(
                              c.code,
                              style: const TextStyle(
                                color: AppColors.muted,
                                fontWeight: FontWeight.w600,
                              ),
                            ),
                          ],
                        ),
                      ),
                    );
                  },
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

