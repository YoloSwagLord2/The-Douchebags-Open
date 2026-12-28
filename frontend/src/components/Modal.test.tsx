// @vitest-environment jsdom
import { act } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { Modal } from "./Modal";

(globalThis as { IS_REACT_ACT_ENVIRONMENT?: boolean }).IS_REACT_ACT_ENVIRONMENT = true;

let host: HTMLDivElement;
let root: Root;

beforeEach(() => {
  host = document.createElement("div");
  document.body.appendChild(host);
  root = createRoot(host);
});

afterEach(() => {
  act(() => root.unmount());
  host.remove();
});

function press(key: string) {
  act(() => {
    document.dispatchEvent(new KeyboardEvent("keydown", { key, bubbles: true }));
  });
}

describe("Modal", () => {
  it("is announced as a dialog labelled by its title", () => {
    act(() => root.render(<Modal open onClose={() => undefined} title="Hole in one">Body</Modal>));

    const dialog = host.querySelector('[role="dialog"]');
    expect(dialog?.getAttribute("aria-modal")).toBe("true");
    const labelId = dialog?.getAttribute("aria-labelledby");
    expect(labelId && document.getElementById(labelId)?.textContent).toBe("Hole in one");
  });

  it("closes on Escape", () => {
    const onClose = vi.fn();
    act(() => root.render(<Modal open onClose={onClose}>Body</Modal>));

    press("Escape");

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it("does not listen while closed", () => {
    const onClose = vi.fn();
    act(() => root.render(<Modal open={false} onClose={onClose}>Body</Modal>));

    press("Escape");

    expect(onClose).not.toHaveBeenCalled();
    expect(host.querySelector('[role="dialog"]')).toBeNull();
  });

  it("only the top dialog reacts to Escape", () => {
    const closeLower = vi.fn();
    const closeUpper = vi.fn();
    act(() =>
      root.render(
        <>
          <Modal open onClose={closeLower}>Lower</Modal>
          <Modal open onClose={closeUpper}>Upper</Modal>
        </>,
      ),
    );

    press("Escape");

    expect(closeUpper).toHaveBeenCalledTimes(1);
    expect(closeLower).not.toHaveBeenCalled();
  });

  it("moves focus into the dialog and gives it back on close", () => {
    const trigger = document.createElement("button");
    document.body.appendChild(trigger);
    trigger.focus();

    act(() => root.render(<Modal open onClose={() => undefined}>Body</Modal>));
    expect(host.querySelector('[role="dialog"]')?.contains(document.activeElement)).toBe(true);

    act(() => root.render(<Modal open={false} onClose={() => undefined}>Body</Modal>));
    expect(document.activeElement).toBe(trigger);
    trigger.remove();
  });
});
