import 'package:flutter_test/flutter_test.dart';
import 'package:meditwin/main.dart';

void main() {
  testWidgets('MediTwin splash renders', (tester) async {
    await tester.pumpWidget(const MediTwinApp());
    expect(find.text('MediTwin'), findsOneWidget);
    await tester.pump(const Duration(seconds: 3));
  });
}
