import { AlertCircle, AlertTriangle, X } from 'lucide-react';

type CompileNotice = {
  tone: 'error' | 'warning' | 'info';
  stage: 'before_compile' | 'during_compile' | 'compile_request';
  title: string;
  message: string;
  details: string[];
};

type GraphValidationPayload = {
  warnings: string[];
  infos: string[];
};

type ToolbarValidationBannersProps = {
  compileNotice: CompileNotice | null;
  showWarnings: boolean;
  pendingCompile: boolean;
  graphValidation: GraphValidationPayload | null;
  onDismissCompileNotice: () => void;
  onDismissWarnings: () => void;
  onCompileAnyway: () => void;
};

export default function ToolbarValidationBanners({
  compileNotice,
  showWarnings,
  pendingCompile,
  graphValidation,
  onDismissCompileNotice,
  onDismissWarnings,
  onCompileAnyway,
}: ToolbarValidationBannersProps) {
  return (
    <>
      {compileNotice && (
        <div className="validation-banner">
          <div className={`validation-banner-content ${compileNotice.tone === 'error' ? 'validation-banner-error' : compileNotice.tone === 'warning' ? 'validation-banner-warning' : 'validation-banner-info'}`}>
            <div className="validation-banner-header">
              <AlertCircle size={16} className={compileNotice.tone === 'error' ? 'text-red-400' : compileNotice.tone === 'warning' ? 'text-amber-400' : 'text-cyan-400'} />
              <span className="validation-banner-title">{compileNotice.title}</span>
              <button onClick={onDismissCompileNotice} className="validation-banner-close">
                <X size={14} />
              </button>
            </div>
            <div className="text-xs text-slate-200 leading-5">{compileNotice.message}</div>
            {compileNotice.details.length > 0 && (
              <ul className="validation-banner-list mt-3">
                {compileNotice.details.map((detail, index) => (
                  <li key={`${compileNotice.stage}-${index}`}>{detail}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}

      {showWarnings && pendingCompile && graphValidation && graphValidation.warnings.length > 0 && (
        <div className="validation-banner">
          <div className="validation-banner-content">
            <div className="validation-banner-header">
              <AlertTriangle size={16} className="text-amber-400" />
              <span className="validation-banner-title">Graph validation</span>
              <button onClick={onDismissWarnings} className="validation-banner-close">
                <X size={14} />
              </button>
            </div>
            <ul className="validation-banner-list">
              {graphValidation.warnings.map((warning, index) => (
                <li key={index}>{warning}</li>
              ))}
            </ul>
            {graphValidation.infos.length > 0 && (
              <div className="mt-3 text-[11px] text-slate-400 space-y-1">
                {graphValidation.infos.slice(0, 5).map((info, index) => (
                  <div key={`info-${index}`}>• {info}</div>
                ))}
              </div>
            )}
            <div className="validation-banner-actions">
              <button onClick={onDismissWarnings} className="validation-btn-cancel">
                Cancel
              </button>
              <button onClick={onCompileAnyway} className="validation-btn-confirm">
                Compile anyway
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
