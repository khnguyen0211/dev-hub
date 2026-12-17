// Theme (light, dark, system) and language (EN, VI) switches, the same on the rail and the sign-in page.
import { useI18n, type Lang } from "../../lib/i18n";
import { useTheme, type ThemeChoice } from "../../lib/theme";
import { Icon } from "../ui/Icon";
import { Seg } from "../ui/Seg";

export function PreferenceControls() {
  const { t, lang, setLang } = useI18n();
  const theme = useTheme();
  return (
    <>
      <Seg<ThemeChoice> mini label={t("Theme", "Giao diện")} value={theme.choice} onChange={theme.setChoice} options={[
        { value: "light", label: <Icon name="sun" small />, title: t("Light", "Sáng") },
        { value: "dark", label: <Icon name="moon" small />, title: t("Dark", "Tối") },
        { value: "system", label: <Icon name="system" small />, title: t("System", "Theo hệ thống") },
      ]} />
      <Seg<Lang> mini label={t("Language", "Ngôn ngữ")} value={lang} onChange={setLang}
        options={[{ value: "en", label: "EN" }, { value: "vi", label: "VI" }]} />
    </>
  );
}
