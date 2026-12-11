using System;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Text;
using BepInEx;
using BepInEx.Configuration;
using BepInEx.Logging;
using HarmonyLib;
using HollywoodInc;
using HollywoodInc.Data;
using TMPro;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.SceneManagement;
using UnityEngine.TextCore.LowLevel;

namespace TheExecutiveKODynamicFont
{
    [BepInPlugin(PLUGIN_GUID, PLUGIN_NAME, PLUGIN_VERSION)]
    public class Plugin : BaseUnityPlugin
    {
        public const string PLUGIN_GUID = "com.theexecutive.ko.dynamicfont";
        public const string PLUGIN_NAME = "The Executive KO Dynamic Font & UX";
        public const string PLUGIN_VERSION = "1.0.0";

        internal static ManualLogSource Log;
        internal static ConfigEntry<bool> EnableDynamicFont;
        internal static ConfigEntry<bool> PatchLanguageDropdownName;
        internal static ConfigEntry<bool> PatchKoreanDateFormat;
        internal static ConfigEntry<bool> PatchKoreanParticles;

        private static TMP_FontAsset _dynamicKrFont;
        private static bool _loggedFontMissing;
        private static readonly HashSet<int> _patchedAssetIds = new HashSet<int>();

        private void Awake()
        {
            Log = base.Logger;

            EnableDynamicFont = Config.Bind(
                "General",
                "EnableDynamicFont",
                true,
                "Add a dynamic Noto Sans KR TMP_FontAsset fallback so all 11,172 Hangul syllables render cleanly."
            );
            PatchLanguageDropdownName = Config.Bind(
                "UX",
                "PatchLanguageDropdownName",
                true,
                "Display Settings.Language.ko as '한국어' even when the UI is in English or another language."
            );
            PatchKoreanDateFormat = Config.Bind(
                "UX",
                "PatchKoreanDateFormat",
                true,
                "Format Korean text dates in natural Year-Month-Day order (e.g. 1970년 1월)."
            );
            PatchKoreanParticles = Config.Bind(
                "UX",
                "PatchKoreanParticles",
                true,
                "Automatically resolve Korean particles like 이(가), 은(는), 을(를), 와(과), (으)로 based on dynamic values."
            );

            Harmony harmony = new Harmony(PLUGIN_GUID);
            harmony.PatchAll(typeof(Hooks));

            if (EnableDynamicFont.Value)
            {
                SceneManager.sceneLoaded += OnSceneLoaded;
                StartCoroutine(BootstrapDynamicFontRoutine());
            }

            Log.LogInfo(PLUGIN_NAME + " v" + PLUGIN_VERSION + " initialized.");
        }

        private void OnDestroy()
        {
            SceneManager.sceneLoaded -= OnSceneLoaded;
        }

        private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
        {
            if (EnableDynamicFont.Value)
            {
                AttachDynamicFallback();
            }
        }

        private IEnumerator BootstrapDynamicFontRoutine()
        {
            // Retry across initial frames while scenes and TMP assets finish loading.
            for (int i = 0; i < 20; i++)
            {
                if (AttachDynamicFallback())
                {
                    yield break;
                }
                yield return null;
            }
        }

        internal static bool AttachDynamicFallback()
        {
            if (_dynamicKrFont == null)
            {
                Font srcFont = FindEmbeddedNotoKrFont();
                if (srcFont == null)
                {
                    if (!_loggedFontMissing)
                    {
                        _loggedFontMissing = true;
                        Log.LogDebug("Embedded NotoSansKR Font not yet loaded; waiting for scene load.");
                    }
                    return false;
                }

                _dynamicKrFont = TMP_FontAsset.CreateFontAsset(
                    srcFont,
                    48,
                    5,
                    GlyphRenderMode.SDFAA,
                    1024,
                    1024,
                    AtlasPopulationMode.Dynamic,
                    true
                );
                if (_dynamicKrFont == null)
                {
                    Log.LogWarning("TMP_FontAsset.CreateFontAsset returned null.");
                    return false;
                }

                _dynamicKrFont.name = "NOTOSANSKR-DYNAMIC-KO-FALLBACK";
                _dynamicKrFont.hideFlags = HideFlags.HideAndDontSave;
                if (_dynamicKrFont.material != null)
                {
                    _dynamicKrFont.material.hideFlags = HideFlags.HideAndDontSave;
                }
                if (_dynamicKrFont.atlasTextures != null)
                {
                    for (int i = 0; i < _dynamicKrFont.atlasTextures.Length; i++)
                    {
                        if (_dynamicKrFont.atlasTextures[i] != null)
                        {
                            _dynamicKrFont.atlasTextures[i].hideFlags = HideFlags.HideAndDontSave;
                        }
                    }
                }
                DontDestroyOnLoad(_dynamicKrFont);
                Log.LogInfo("Created dynamic Korean TMP_FontAsset from embedded font: " + srcFont.name);
            }

            bool attachedAny = false;

            // Attach to global TMP_Settings fallback list (covers VarelaRound, DanielBD, BroadW, user inputs, etc.)
            List<TMP_FontAsset> globalFallbacks = TMP_Settings.fallbackFontAssets;
            if (globalFallbacks != null && !ContainsFont(globalFallbacks, _dynamicKrFont))
            {
                globalFallbacks.Add(_dynamicKrFont);
                attachedAny = true;
                Log.LogInfo("Attached dynamic Korean fallback to TMP_Settings.fallbackFontAssets.");
            }

            // Attach to loaded base TMP_FontAssets directly for Korean/Language fallback lookup
            TMP_FontAsset[] loadedFonts = Resources.FindObjectsOfTypeAll<TMP_FontAsset>();
            if (loadedFonts != null)
            {
                for (int i = 0; i < loadedFonts.Length; i++)
                {
                    TMP_FontAsset fa = loadedFonts[i];
                    if (fa == null || fa == _dynamicKrFont)
                    {
                        continue;
                    }
                    string n = fa.name;
                    if (string.IsNullOrEmpty(n))
                    {
                        continue;
                    }
                    if (n.IndexOf("NOTOSANSKR-VARIABLEFONT_WGHT 4 BASE", StringComparison.OrdinalIgnoreCase) >= 0
                        || n.IndexOf("NOTOSANSKR-VARIABLEFONT_WGHT 4_LANGUAGE_FALLBACK", StringComparison.OrdinalIgnoreCase) >= 0
                        || n.IndexOf("NOTOSANSSC-VARIABLEFONT_WGHT 4 BASE", StringComparison.OrdinalIgnoreCase) >= 0)
                    {
                        if (AddFallbackIfMissing(fa, _dynamicKrFont))
                        {
                            attachedAny = true;
                            Log.LogInfo("Attached dynamic Korean fallback to TMP_FontAsset: " + n);
                        }
                    }
                }
            }

            return attachedAny || _patchedAssetIds.Count > 0;
        }

        private static Font FindEmbeddedNotoKrFont()
        {
            Font[] fonts = Resources.FindObjectsOfTypeAll<Font>();
            if (fonts == null)
            {
                return null;
            }
            Font fallbackCandidate = null;
            for (int i = 0; i < fonts.Length; i++)
            {
                Font f = fonts[i];
                if (f == null || string.IsNullOrEmpty(f.name))
                {
                    continue;
                }
                if (string.Equals(f.name, "NOTOSANSKR-VARIABLEFONT_WGHT 4", StringComparison.OrdinalIgnoreCase))
                {
                    return f;
                }
                if (f.name.IndexOf("NOTOSANSKR", StringComparison.OrdinalIgnoreCase) >= 0)
                {
                    fallbackCandidate = f;
                }
            }
            return fallbackCandidate;
        }

        private static bool AddFallbackIfMissing(TMP_FontAsset target, TMP_FontAsset fallback)
        {
            int id = target.GetInstanceID();
            if (_patchedAssetIds.Contains(id))
            {
                if (target.fallbackFontAssetTable != null && ContainsFont(target.fallbackFontAssetTable, fallback))
                {
                    return false;
                }
            }
            if (target.fallbackFontAssetTable == null)
            {
                target.fallbackFontAssetTable = new List<TMP_FontAsset>();
            }
            if (!ContainsFont(target.fallbackFontAssetTable, fallback))
            {
                target.fallbackFontAssetTable.Add(fallback);
                _patchedAssetIds.Add(id);
                return true;
            }
            _patchedAssetIds.Add(id);
            return false;
        }

        private static bool ContainsFont(List<TMP_FontAsset> list, TMP_FontAsset item)
        {
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i] == item)
                {
                    return true;
                }
            }
            return false;
        }

        internal static bool IsKoreanActive()
        {
            LocSvc inst = LocSvc.I;
            return inst != null && string.Equals(inst.currentCode, "ko", StringComparison.OrdinalIgnoreCase);
        }

        internal static class Hooks
        {
            [HarmonyPatch(typeof(LocDB), "Get", new Type[] { typeof(string), typeof(string), typeof(bool) })]
            [HarmonyPostfix]
            private static void LocDBGetPostfix(string key, string code, bool optional, ref string __result)
            {
                if (!EnableDynamicFont.Value || !PatchLanguageDropdownName.Value)
                {
                    return;
                }
                if (string.Equals(key, "settings.language.ko", StringComparison.OrdinalIgnoreCase))
                {
                    __result = "한국어";
                }
            }

            [HarmonyPatch(typeof(LocSvc), "GetDate", new Type[] { typeof(Date), typeof(DateFormats) })]
            [HarmonyPrefix]
            private static bool GetDatePrefix(Date date, DateFormats format, ref string __result)
            {
                if (!PatchKoreanDateFormat.Value || !IsKoreanActive())
                {
                    return true;
                }

                int dayOfMonth = date.Day + (date.Week - 1) * 7;
                switch (format)
                {
                    case DateFormats.YMD_TXT:
                        __result = date.Year.ToString() + "년 " + date.Month.ToString() + "월 " + dayOfMonth.ToString() + "일";
                        return false;
                    case DateFormats.YM_TXT:
                    case DateFormats.YM_HUD:
                        __result = date.Year.ToString() + "년 " + date.Month.ToString() + "월";
                        return false;
                    case DateFormats.YQ_TXT:
                        __result = date.Year.ToString() + "년 " + date.Quarter.ToString() + "분기";
                        return false;
                    case DateFormats.YM_SHORT:
                        __result = (date.Year % 100).ToString("D2") + "년 " + date.Month.ToString() + "월";
                        return false;
                    case DateFormats.YQ_SHORT:
                        __result = (date.Year % 100).ToString("D2") + "년 " + date.Quarter.ToString() + "분기";
                        return false;
                    case DateFormats.YS_SHORT:
                        __result = (date.Year % 100).ToString("D2") + "년 " + (date.Semester == 1 ? "상반기" : "하반기");
                        return false;
                    default:
                        return true;
                }
            }

            [HarmonyPatch(typeof(LocSvc), "InjectData", new Type[] {
                typeof(string), typeof(object), typeof(object), typeof(object),
                typeof(object), typeof(object), typeof(object)
            })]
            [HarmonyPostfix]
            private static void InjectDataPostfix(ref string __result)
            {
                if (!PatchKoreanParticles.Value || string.IsNullOrEmpty(__result) || !IsKoreanActive())
                {
                    return;
                }
                if (__result.IndexOf('(') < 0)
                {
                    return;
                }
                __result = KoreanParticleResolver.Resolve(__result);
            }
        }
    }

    internal static class KoreanParticleResolver
    {
        private static readonly string[] Patterns = new string[]
        {
            "이(가)", "가(이)",
            "은(는)", "는(은)",
            "을(를)", "를(을)",
            "와(과)", "과(와)",
            "(으)로"
        };

        public static string Resolve(string input)
        {
            StringBuilder sb = new StringBuilder(input.Length);
            int i = 0;
            int len = input.Length;
            while (i < len)
            {
                string matched = null;
                for (int p = 0; p < Patterns.Length; p++)
                {
                    string pat = Patterns[p];
                    if (i + pat.Length <= len && string.CompareOrdinal(input, i, pat, 0, pat.Length) == 0)
                    {
                        matched = pat;
                        break;
                    }
                }

                if (matched != null)
                {
                    int batchim = GetPrecedingBatchimState(sb);
                    if (batchim >= 0)
                    {
                        bool hasCoda = batchim > 0;
                        bool isRieul = batchim == 8;
                        if (matched == "이(가)" || matched == "가(이)")
                        {
                            sb.Append(hasCoda ? "이" : "가");
                        }
                        else if (matched == "은(는)" || matched == "는(은)")
                        {
                            sb.Append(hasCoda ? "은" : "는");
                        }
                        else if (matched == "을(를)" || matched == "를(을)")
                        {
                            sb.Append(hasCoda ? "을" : "를");
                        }
                        else if (matched == "와(과)" || matched == "과(와)")
                        {
                            sb.Append(hasCoda ? "과" : "와");
                        }
                        else if (matched == "(으)로")
                        {
                            sb.Append((!hasCoda || isRieul) ? "로" : "으로");
                        }
                        i += matched.Length;
                        continue;
                    }
                }

                sb.Append(input[i]);
                i++;
            }
            return sb.ToString();
        }

        // Returns: -1 if unknown/no preceding syllable, 0 if vowel ending, 1..27 if coda (8 == ㄹ).
        private static int GetPrecedingBatchimState(StringBuilder sb)
        {
            int idx = sb.Length - 1;
            // Skip trailing TMP rich tags (<...>) and closing quotes/brackets/whitespace
            while (idx >= 0)
            {
                char c = sb[idx];
                if (c == '>')
                {
                    int open = -1;
                    for (int j = idx - 1; j >= 0; j--)
                    {
                        if (sb[j] == '<')
                        {
                            open = j;
                            break;
                        }
                    }
                    if (open >= 0)
                    {
                        idx = open - 1;
                        continue;
                    }
                }
                if (c == '\'' || c == '"' || c == '”' || c == '’' || c == ')' || c == ']' || c == '}' || c == ' ' || c == '\u00A0')
                {
                    idx--;
                    continue;
                }
                break;
            }

            if (idx < 0)
            {
                return -1;
            }

            char ch = sb[idx];
            if (ch >= 0xAC00 && ch <= 0xD7A3)
            {
                return (ch - 0xAC00) % 28;
            }
            if (ch >= '0' && ch <= '9')
            {
                // 0(영), 1(일), 3(삼), 6(육), 7(칠), 8(팔) have batchim (1/7/8 are ㄹ=8!)
                switch (ch)
                {
                    case '0':
                    case '3':
                    case '6':
                        return 1;
                    case '1':
                    case '7':
                    case '8':
                        return 8;
                    default:
                        return 0;
                }
            }
            if ((ch >= 'A' && ch <= 'Z') || (ch >= 'a' && ch <= 'z'))
            {
                char up = char.ToUpperInvariant(ch);
                // Common English letter endings in Korean pronunciation with coda: L(8), M, N, R(8)
                if (up == 'L' || up == 'R')
                {
                    return 8;
                }
                if (up == 'M' || up == 'N')
                {
                    return 1;
                }
                return 0;
            }
            return -1;
        }
    }
}
