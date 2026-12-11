<!-- ═══════════════════════════ HEADER ═══════════════════════════ -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:000000,50:0B1F17,100:00553A&height=220&section=header&text=Rahul%20Kundan&fontSize=64&fontColor=00FF9C&fontAlignY=36&desc=Smart%20Contract%20Security%20Researcher&descSize=20&descAlignY=58&animation=fadeIn" width="100%" alt="Rahul Kundan — Smart Contract Security Researcher"/>
</p>

<p align="center">
  <a href="https://github.com/Kundanrahul">
    <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=500&size=20&duration=3000&pause=900&color=00FF9C&background=0D1117&center=true&vCenter=true&width=640&height=48&lines=%24+whoami+%E2%86%92+smart+contract+auditor;%24+focus+%E2%86%92+DeFi+lending+%E2%80%A2+oracles+%E2%80%A2+access+control;%24+toolkit+%E2%86%92+Solidity+%E2%80%A2+Foundry+%E2%80%A2+Slither;%24+mission+%E2%86%92+find+the+bug+before+the+attacker+does" alt="Typing banner"/>
  </a>
</p>

<p align="center">
  <a href="https://linkedin.com/in/rahul-kundan-63b4b3248/"><img src="https://img.shields.io/badge/LinkedIn-0D1117?style=for-the-badge&logo=linkedin&logoColor=00FF9C" alt="LinkedIn"/></a>
  <a href="https://pf-rk.vercel.app/"><img src="https://img.shields.io/badge/Portfolio-0D1117?style=for-the-badge&logo=vercel&logoColor=00FF9C" alt="Portfolio"/></a>
  <a href="mailto:rahulkundan60@gmail.com"><img src="https://img.shields.io/badge/Email-0D1117?style=for-the-badge&logo=gmail&logoColor=00FF9C" alt="Email"/></a>
  <a href="https://github.com/Kundanrahul/audit-report"><img src="https://img.shields.io/badge/Audit_Reports-0D1117?style=for-the-badge&logo=github&logoColor=00FF9C" alt="Audit Reports"/></a>
</p>

<!--
  🏁 Add your audit-contest profiles here once you have them, e.g.:
  <a href="https://code4rena.com/@YOUR_HANDLE"><img src="https://img.shields.io/badge/Code4rena-0D1117?style=for-the-badge&logoColor=00FF9C" alt="Code4rena"/></a>
  <a href="https://audits.sherlock.xyz/watson/YOUR_HANDLE"><img src="https://img.shields.io/badge/Sherlock-0D1117?style=for-the-badge&logoColor=00FF9C" alt="Sherlock"/></a>
  <a href="https://cantina.xyz/u/YOUR_HANDLE"><img src="https://img.shields.io/badge/Cantina-0D1117?style=for-the-badge&logoColor=00FF9C" alt="Cantina"/></a>
-->

---

## 🧬 whoami

```solidity
// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title  RahulKundan
/// @notice Reads code the way an attacker does, then writes the fix.
contract RahulKundan {
    string public constant ROLE    = "Smart Contract Security Researcher";
    string public constant FOCUS   = "DeFi lending | Oracles | Access control | Gas";
    string public constant TOOLKIT = "Solidity, Foundry, Slither, OpenZeppelin";
    string public constant MOTTO   = "Transparency. Reproducibility. Credibility.";

    /// @dev One coffee at a time. nonReentrant by nature.
    function contact() external pure returns (string memory) {
        return "rahulkundan60@gmail.com";
    }
}
```

---

## 🛡️ What I Hunt

| Attack surface | What I look for |
| :-- | :-- |
| 🔁 **Reentrancy** | Cross-function & read-only reentrancy, missing guards, state updated after external calls |
| 🔮 **Oracles** | Stale prices, TWAP window manipulation, flash-loan price skew, decimal mismatches |
| 🏦 **Lending & liquidations** | Bad-debt paths, close-factor edge cases, rounding that favours the user |
| 🪙 **Token integrations** | Fee-on-transfer & rebasing tokens, non-standard return values, unsafe approvals |
| 🔐 **Access control** | Unprotected admin functions, centralization & trust assumptions |
| ⛽ **Gas & DoS** | Unbounded loops, griefing vectors, wasteful storage layout |

---

## 🔍 How I Audit

```mermaid
flowchart LR
    A["🎯 Scope &<br/>threat model"] --> B["🔍 Manual<br/>line-by-line review"]
    B --> C["🐍 Static analysis<br/>Slither"]
    C --> D["⚔️ Tests & PoCs<br/>Foundry"]
    D --> E["📝 Report<br/>severity • impact • fix"]
    classDef step fill:#0D1117,stroke:#00FF9C,stroke-width:2px,color:#E6EDF3;
    class A,B,C,D,E step;
```

---

## 🚀 Featured Work

<p align="center">
  <a href="https://github.com/Kundanrahul/MiniMoneyMarket"><img src="https://github-stats-extended.vercel.app/api/pin/?username=Kundanrahul&repo=MiniMoneyMarket&bg_color=0D1117&title_color=00FF9C&text_color=C9D1D9&icon_color=00FF9C&border_color=30363D" alt="MiniMoneyMarket"/></a>
  <a href="https://github.com/Kundanrahul/audit-report"><img src="https://github-stats-extended.vercel.app/api/pin/?username=Kundanrahul&repo=audit-report&bg_color=0D1117&title_color=00FF9C&text_color=C9D1D9&icon_color=00FF9C&border_color=30363D" alt="Audit Reports"/></a>
</p>

**🏦 [MiniMoneyMarket](https://github.com/Kundanrahul/MiniMoneyMarket)**: a lending & borrowing protocol built security-first
- TWAP oracle with staleness checks to blunt flash-loan price manipulation
- `ReentrancyGuard` + `SafeERC20` on token flows
- Close-factor liquidations with a liquidator incentive; utilization-based interest model
- Non-upgradeable by design; Foundry unit tests and `forge snapshot` gas reports

**📑 [Audit Reports](https://github.com/Kundanrahul/audit-report)**: a public security review of MiniMoneyMarket
- Security analysis • Slither report • gas report
- Known issues disclosed openly, trade-offs included

---

## 🧰 Security Toolkit

<p align="center">
  <img src="https://img.shields.io/badge/Solidity-0D1117?style=for-the-badge&logo=solidity&logoColor=00FF9C" alt="Solidity"/>
  <img src="https://img.shields.io/badge/Foundry-0D1117?style=for-the-badge&logo=ethereum&logoColor=00FF9C" alt="Foundry"/>
  <img src="https://img.shields.io/badge/Slither-0D1117?style=for-the-badge" alt="Slither"/>
  <img src="https://img.shields.io/badge/OpenZeppelin-0D1117?style=for-the-badge&logo=openzeppelin&logoColor=00FF9C" alt="OpenZeppelin"/>
  <img src="https://img.shields.io/badge/Ethereum-0D1117?style=for-the-badge&logo=ethereum&logoColor=00FF9C" alt="Ethereum"/>
</p>

---

## 🏆 Highlights

- 🏗️ Designed and built **MiniMoneyMarket**, a reproducible DeFi lending protocol with a TWAP oracle
- 📑 Published a **public audit pack** (security analysis, Slither output, gas report, known issues)
- 🛡️ Hardened code with **reentrancy guards, SafeERC20 and oracle staleness checks**
- ⛽ **Gas optimization** backed by measurable `forge snapshot` reports

---

## 📊 On-chain… er, On-GitHub Activity

<p align="center">
  <img height="165" src="https://github-stats-extended.vercel.app/api?username=Kundanrahul&show_icons=true&bg_color=0D1117&title_color=00FF9C&text_color=C9D1D9&icon_color=00FF9C&border_color=30363D" alt="GitHub stats"/>
  <img height="165" src="https://streak-stats.demolab.com?user=Kundanrahul&background=0D1117&border=30363D&stroke=30363D&ring=00FF9C&fire=00FF9C&currStreakNum=00FF9C&currStreakLabel=00FF9C&sideNums=C9D1D9&sideLabels=C9D1D9&dates=8B949E" alt="GitHub streak"/>
</p>

---

<!-- ═══════════════════════════ FOOTER ═══════════════════════════ -->
<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:00553A,50:0B1F17,100:000000&height=120&section=footer" width="100%" alt=""/>
</p>
