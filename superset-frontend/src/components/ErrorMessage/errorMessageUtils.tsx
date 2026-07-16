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
import { tn } from '@apache-superset/core/translation';

import { IssueCode, IssueCodeProps } from './IssueCode';

/**
 * Sources that render a chart visualization, as opposed to raw results
 * (e.g. SQL Lab). Error messages surface chart-owner guidance only for these.
 */
export const isVisualizationSource = (source?: string): boolean =>
  (['dashboard', 'explore'] as (string | undefined)[]).includes(source);

/**
 * Renders a list of issue codes separated by line breaks, keyed by code so
 * React can reconcile them without warnings.
 */
export const renderIssueCodes = (issueCodes: IssueCodeProps[]) =>
  issueCodes.flatMap((issueCode, idx, arr) => [
    <IssueCode {...issueCode} key={issueCode.code} />,
    idx < arr.length - 1 ? <br key={`br-${issueCode.code}`} /> : null,
  ]);

/**
 * Guidance pointing the user to the chart editors for assistance. Shown when
 * the failing error originates from a chart visualization that exposes owners.
 */
export function ChartEditorHelp({ editors }: { editors: string[] }) {
  return (
    <>
      <br />
      <p>
        {tn(
          'Please reach out to the Chart Editor for assistance.',
          'Please reach out to the Chart Editors for assistance.',
          editors.length,
        )}
      </p>
      <p>
        {tn(
          'Chart Editor: %s',
          'Chart Editors: %s',
          editors.length,
          editors.join(', '),
        )}
      </p>
    </>
  );
}
