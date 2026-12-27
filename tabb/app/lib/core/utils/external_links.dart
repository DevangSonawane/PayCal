import 'package:flutter/widgets.dart';
import 'package:paycal/core/config/app_config.dart';
import 'package:paycal/core/widgets/app_toast.dart';
import 'package:url_launcher/url_launcher.dart';

/// Opens the public legal pages and the support mailbox.
class ExternalLinks {
  const ExternalLinks._();

  static Future<void> privacyPolicy(BuildContext context) =>
      _open(context, AppConfig.privacyPolicyUrl, AppConfig.privacyPolicyUrl);

  static Future<void> terms(BuildContext context) =>
      _open(context, AppConfig.termsUrl, AppConfig.termsUrl);

  static Future<void> support(BuildContext context) => _open(
    context,
    'mailto:${AppConfig.supportEmail}?subject=Tabbb%20support',
    AppConfig.supportEmail,
  );

  static Future<void> _open(
    BuildContext context,
    String url,
    String shown,
  ) async {
    var opened = false;
    try {
      opened = await launchUrl(
        Uri.parse(url),
        mode: LaunchMode.externalApplication,
      );
    } catch (_) {
      // Handled below: a phone without a mail app cannot open mailto links.
    }
    if (!opened && context.mounted) showAppToast(context, shown);
  }
}
