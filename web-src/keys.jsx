// SPDX-License-Identifier: Apache-2.0
/** Wygląd i nazwy przycisków pilota. */
import {
  ArrowDown,
  ArrowLeft,
  ArrowRight,
  ArrowRightToLine,
  ArrowUp,
  Bell,
  Camera,
  CaseSensitive,
  Check,
  CircleX,
  CornerDownLeft,
  Download,
  Hash,
  Heart,
  Home,
  Lightbulb,
  Lock,
  Mail,
  Mic,
  Minus,
  MousePointerClick,
  Move,
  Pause,
  Play,
  Plus,
  Power,
  Printer,
  RefreshCw,
  Search,
  Space,
  Square,
  SquareFunction,
  Star,
  Undo2,
  Upload,
  Volume2,
  X,
} from "lucide-react";
import { useTexts } from "./texts";

export const ICONS = {
  play: Play,
  pause: Pause,
  stop: Square,
  power: Power,
  home: Home,
  back: Undo2,
  refresh: RefreshCw,
  search: Search,
  mail: Mail,
  bell: Bell,
  star: Star,
  heart: Heart,
  check: Check,
  close: X,
  plus: Plus,
  minus: Minus,
  upload: Upload,
  download: Download,
  printer: Printer,
  light: Lightbulb,
  lock: Lock,
  volume: Volume2,
  mic: Mic,
  camera: Camera,
};

/** ikona rodzaju na palecie */
export const KIND_ICONS = {
  arrow: Move,
  letter: CaseSensitive,
  digit: Hash,
  fn: SquareFunction,
  space: Space,
  tab: ArrowRightToLine,
  enter: CornerDownLeft,
  esc: CircleX,
  button: MousePointerClick,
};

export const ARROWS = { up: ArrowUp, down: ArrowDown, left: ArrowLeft, right: ArrowRight };

/** Nazwa przycisku dla czytnika ekranu i nagłówka ustawień. */
export function keyName(element, t) {
  const { type, value } = element;
  if (type === "arrow") return t(`arrow.${value}`);
  if (type === "letter" || type === "digit") return t(`key.${type}`, { value });
  if (type === "fn") return `F${value}`;
  if (type === "button") return element.label || (element.icon ? t(`icon.${element.icon}`) : t("kind.button"));
  return t(`kind.${type}`);
}

export function KeyFace({ element }) {
  const t = useTexts();
  const { type, value } = element;
  if (type === "arrow") {
    const Icon = ARROWS[value];
    return <Icon size={22} aria-hidden />;
  }
  if (type === "letter" || type === "digit") return <span className="xp-big">{value}</span>;
  if (type === "fn") return <span>F{value}</span>;
  if (type === "button") {
    const Icon = ICONS[element.icon];
    return (
      <>
        {Icon && <Icon size={18} aria-hidden />}
        {element.label && <span className="xp-cap">{element.label}</span>}
      </>
    );
  }
  const Icon = { space: Space, tab: ArrowRightToLine, enter: CornerDownLeft }[type];
  return (
    <>
      {Icon && <Icon size={16} aria-hidden />}
      <span className="xp-cap">{t(`kind.${type}`)}</span>
    </>
  );
}
