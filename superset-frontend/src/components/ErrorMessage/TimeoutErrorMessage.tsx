/**
 * Licensed to the Apache Software Foundation (ASF) under one
 * or more contributor license agreements.  See the NOTICE file
 * distributed with this work for additional information
 * regarding copyright ownership.  The ASF licenses this file
 * to you under the Apache License, Version 2.0 (the
 * "License"); you may not use this file except in compliance
 * with the License.  You may obtain a copy of the License at
 *
 *   http://www.apache.org/licenses/LICENSE-2.0
 *
 * Unless required by applicable law or agreed to in writing,
 * software distributed under the License is distributed on an
 * "AS IS" BASIS, WITHOUT WARRANTIES OR CONDITIONS OF ANY
 * KIND, either express or implied.  See the License for the
 * specific language governing permissions and limitations
 * under the License.
 */
import { t } from '@apache-superset/core/translation';
import { tn } from '@apache-superset/core/translation';

import type { ErrorMessageComponentProps } from './types';
import { ErrorAlert } from './ErrorAlert';
import {
  ChartEditorHelp,
  isVisualizationSource,
  renderIssueCodes,
} from './errorMessageUtils';

interface TimeoutErrorExtra {
  issue_codes: {
    code: number;
    message: string;
  }[];
  editors?: string[];
  timeout: number;
}

export function TimeoutErrorMessage({
  error,
  source,
  closable,
}: ErrorMessageComponentProps<TimeoutErrorExtra>) {
  const { extra, level } = error;

  const isVisualization = isVisualizationSource(source);

  const subtitle = isVisualization
    ? tn(
        'We’re having trouble loading this visualization. Queries are set to timeout after %s second.',
        'We’re having trouble loading this visualization. Queries are set to timeout after %s seconds.',
        extra.timeout,
        extra.timeout,
      )
    : tn(
        'We’re having trouble loading these results. Queries are set to timeout after %s second.',
        'We’re having trouble loading these results. Queries are set to timeout after %s seconds.',
        extra.timeout,
        extra.timeout,
      );

  const body = (
    <>
      <p>
        {t('This may be triggered by:')}
        <br />
        {renderIssueCodes(extra.issue_codes)}
      </p>
      {isVisualization && extra.editors && (
        <ChartEditorHelp editors={extra.editors} />
      )}
    </>
  );

  return (
    <ErrorAlert
      errorType={t('Timeout error')}
      message={subtitle}
      type={level}
      descriptionDetails={body}
      closable={closable}
    />
  );
}
