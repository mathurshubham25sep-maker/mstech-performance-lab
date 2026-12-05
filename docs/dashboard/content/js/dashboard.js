/*
   Licensed to the Apache Software Foundation (ASF) under one or more
   contributor license agreements.  See the NOTICE file distributed with
   this work for additional information regarding copyright ownership.
   The ASF licenses this file to You under the Apache License, Version 2.0
   (the "License"); you may not use this file except in compliance with
   the License.  You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
*/
var showControllersOnly = false;
var seriesFilter = "";
var filtersOnlySampleSeries = true;

/*
 * Add header in statistics table to group metrics by category
 * format
 *
 */
function summaryTableHeader(header) {
    var newRow = header.insertRow(-1);
    newRow.className = "tablesorter-no-sort";
    var cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Requests";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 3;
    cell.innerHTML = "Executions";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 7;
    cell.innerHTML = "Response Times (ms)";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 1;
    cell.innerHTML = "Throughput";
    newRow.appendChild(cell);

    cell = document.createElement('th');
    cell.setAttribute("data-sorter", false);
    cell.colSpan = 2;
    cell.innerHTML = "Network (KB/sec)";
    newRow.appendChild(cell);
}

/*
 * Populates the table identified by id parameter with the specified data and
 * format
 *
 */
function createTable(table, info, formatter, defaultSorts, seriesIndex, headerCreator) {
    var tableRef = table[0];

    // Create header and populate it with data.titles array
    var header = tableRef.createTHead();

    // Call callback is available
    if(headerCreator) {
        headerCreator(header);
    }

    var newRow = header.insertRow(-1);
    for (var index = 0; index < info.titles.length; index++) {
        var cell = document.createElement('th');
        cell.innerHTML = info.titles[index];
        newRow.appendChild(cell);
    }

    var tBody;

    // Create overall body if defined
    if(info.overall){
        tBody = document.createElement('tbody');
        tBody.className = "tablesorter-no-sort";
        tableRef.appendChild(tBody);
        var newRow = tBody.insertRow(-1);
        var data = info.overall.data;
        for(var index=0;index < data.length; index++){
            var cell = newRow.insertCell(-1);
            cell.innerHTML = formatter ? formatter(index, data[index]): data[index];
        }
    }

    // Create regular body
    tBody = document.createElement('tbody');
    tableRef.appendChild(tBody);

    var regexp;
    if(seriesFilter) {
        regexp = new RegExp(seriesFilter, 'i');
    }
    // Populate body with data.items array
    for(var index=0; index < info.items.length; index++){
        var item = info.items[index];
        if((!regexp || filtersOnlySampleSeries && !info.supportsControllersDiscrimination || regexp.test(item.data[seriesIndex]))
                &&
                (!showControllersOnly || !info.supportsControllersDiscrimination || item.isController)){
            if(item.data.length > 0) {
                var newRow = tBody.insertRow(-1);
                for(var col=0; col < item.data.length; col++){
                    var cell = newRow.insertCell(-1);
                    cell.innerHTML = formatter ? formatter(col, item.data[col]) : item.data[col];
                }
            }
        }
    }

    // Add support of columns sort
    table.tablesorter({sortList : defaultSorts});
}

$(document).ready(function() {

    // Customize table sorter default options
    $.extend( $.tablesorter.defaults, {
        theme: 'blue',
        cssInfoBlock: "tablesorter-no-sort",
        widthFixed: true,
        widgets: ['zebra']
    });

    var data = {"OkPercent": 99.95793328714244, "KoPercent": 0.04206671285756706};
    var dataset = [
        {
            "label" : "FAIL",
            "data" : data.KoPercent,
            "color" : "#FF6347"
        },
        {
            "label" : "PASS",
            "data" : data.OkPercent,
            "color" : "#9ACD32"
        }];
    $.plot($("#flot-requests-summary"), dataset, {
        series : {
            pie : {
                show : true,
                radius : 1,
                label : {
                    show : true,
                    radius : 3 / 4,
                    formatter : function(label, series) {
                        return '<div style="font-size:8pt;text-align:center;padding:2px;color:white;">'
                            + label
                            + '<br/>'
                            + Math.round10(series.percent, -2)
                            + '%</div>';
                    },
                    background : {
                        opacity : 0.5,
                        color : '#000'
                    }
                }
            }
        },
        legend : {
            show : true
        }
    });

    // Creates APDEX table
    createTable($("#apdexTable"), {"supportsControllersDiscrimination": true, "overall": {"data": [0.9995216118865375, 1000, 3000, "Total"], "isController": false}, "titles": ["Apdex", "T (Toleration threshold)", "F (Frustration threshold)", "Label"], "items": [{"data": [1.0, 1000, 3000, "POST booking"], "isController": false}, {"data": [1.0, 1000, 3000, "DELETE booking"], "isController": false}, {"data": [0.9909553420011306, 1000, 3000, "WEB_07_Checkout"], "isController": true}, {"data": [1.0, 1000, 3000, "API_06_Delete_Booking"], "isController": true}, {"data": [1.0, 1000, 3000, "WEB_08_Sign_Out"], "isController": true}, {"data": [1.0, 1000, 3000, "Open product"], "isController": false}, {"data": [1.0, 1000, 3000, "WEB_09_Register"], "isController": true}, {"data": [1.0, 1000, 3000, "GET bookings by name"], "isController": false}, {"data": [1.0, 1000, 3000, "GET booking by id"], "isController": false}, {"data": [1.0, 1000, 3000, "API_04_Update_Booking"], "isController": true}, {"data": [1.0, 1000, 3000, "Submit login"], "isController": false}, {"data": [1.0, 1000, 3000, "WEB_02_Search_Product"], "isController": true}, {"data": [1.0, 1000, 3000, "API_03_Get_Booking"], "isController": true}, {"data": [1.0, 1000, 3000, "WEB_05_Sign_In"], "isController": true}, {"data": [0.99977856510186, 1000, 3000, "Home page (with images & CSS)"], "isController": false}, {"data": [1.0, 1000, 3000, "Open registration form"], "isController": false}, {"data": [1.0, 1000, 3000, "Sign out"], "isController": false}, {"data": [1.0, 1000, 3000, "PATCH partial update"], "isController": false}, {"data": [1.0, 1000, 3000, "Open sign-in form (new user)"], "isController": false}, {"data": [1.0, 1000, 3000, "API_02_Create_Booking"], "isController": true}, {"data": [1.0, 1000, 3000, "Search keyword"], "isController": false}, {"data": [1.0, 1000, 3000, "Sign out new user"], "isController": false}, {"data": [1.0, 1000, 3000, "GET found booking"], "isController": false}, {"data": [1.0, 1000, 3000, "Login as new user"], "isController": false}, {"data": [1.0, 1000, 3000, "API_05_Search_Bookings"], "isController": true}, {"data": [1.0, 1000, 3000, "Add item to cart"], "isController": false}, {"data": [1.0, 1000, 3000, "API_01_Auth_Token"], "isController": true}, {"data": [1.0, 1000, 3000, "Open item"], "isController": false}, {"data": [1.0, 1000, 3000, "HC_02 Restful-Booker ping"], "isController": false}, {"data": [0.9909553420011306, 1000, 3000, "Confirm order"], "isController": false}, {"data": [0.99977856510186, 1000, 3000, "WEB_01_Home"], "isController": true}, {"data": [1.0, 1000, 3000, "HC_01 JPetStore home"], "isController": false}, {"data": [1.0, 1000, 3000, "Open sign-in form"], "isController": false}, {"data": [1.0, 1000, 3000, "PUT full update"], "isController": false}, {"data": [1.0, 1000, 3000, "WEB_03_View_Product"], "isController": true}, {"data": [1.0, 1000, 3000, "Open category"], "isController": false}, {"data": [1.0, 1000, 3000, "Create token"], "isController": false}, {"data": [1.0, 1000, 3000, "WEB_04_View_Item"], "isController": true}, {"data": [1.0, 1000, 3000, "WEB_02_Browse_Category"], "isController": true}, {"data": [1.0, 1000, 3000, "Save new account"], "isController": false}, {"data": [1.0, 1000, 3000, "Submit payment & address"], "isController": false}, {"data": [1.0, 1000, 3000, "WEB_06_Add_To_Cart"], "isController": true}, {"data": [1.0, 1000, 3000, "Open order form"], "isController": false}]}, function(index, item){
        switch(index){
            case 0:
                item = item.toFixed(3);
                break;
            case 1:
            case 2:
                item = formatDuration(item);
                break;
        }
        return item;
    }, [[0, 0]], 3);

    // Create statistics table
    createTable($("#statisticsTable"), {"supportsControllersDiscrimination": true, "overall": {"data": ["Total", 40412, 17, 0.04206671285756706, 4.4773582104325715, 0, 827, 3.0, 8.0, 11.0, 20.0, 67.31047899503982, 649.4696927721643, 48.76722952532721], "isController": false}, "titles": ["Label", "#Samples", "FAIL", "Error %", "Average", "Min", "Max", "Median", "90th pct", "95th pct", "99th pct", "Transactions/s", "Received", "Sent"], "items": [{"data": ["POST booking", 675, 0, 0.0, 1.700740740740741, 0, 23, 2.0, 3.0, 3.0, 6.240000000000009, 1.126221950816636, 0.47930585414341226, 0.4122213487050116], "isController": false}, {"data": ["DELETE booking", 657, 0, 0.0, 1.6544901065449, 0, 44, 1.0, 3.0, 3.0, 6.419999999999959, 1.0972695191220507, 0.256100991279463, 0.2571676506115148], "isController": false}, {"data": ["WEB_07_Checkout", 1769, 16, 0.9044657998869418, 12.210288298473685, 3, 966, 10.0, 15.0, 18.0, 39.0, 3.013063991415578, 45.48394858661494, 4.054689629072916], "isController": true}, {"data": ["API_06_Delete_Booking", 659, 0, 0.0, 1.6494688922610006, 0, 44, 1.0, 3.0, 3.0, 6.399999999999977, 1.1034145573700223, 0.25675363957273245, 0.2578230171816214], "isController": true}, {"data": ["WEB_08_Sign_Out", 1769, 0, 0.0, 2.308083663086491, 0, 71, 2.0, 3.0, 4.0, 10.0, 3.0146865850707405, 15.032216507198438, 1.4278544860930753], "isController": true}, {"data": ["Open product", 4481, 0, 0.0, 4.689355054675268, 1, 684, 4.0, 6.0, 7.0, 19.0, 7.518796992481203, 28.409036239372423, 1.9836996731605292], "isController": false}, {"data": ["WEB_09_Register", 445, 0, 0.0, 16.874157303370776, 6, 345, 15.0, 21.0, 27.399999999999977, 55.16000000000008, 0.763367945064955, 18.772787122840484, 2.3122503508061683], "isController": true}, {"data": ["GET bookings by name", 665, 0, 0.0, 1.6676691729323319, 0, 16, 1.0, 3.0, 3.699999999999932, 6.0, 1.1099168146555753, 0.36696559487368646, 0.2150447529099849], "isController": false}, {"data": ["GET booking by id", 673, 0, 0.0, 1.7399702823179772, 0, 52, 2.0, 3.0, 3.0, 5.0, 1.1272257684145646, 0.4478188448322644, 0.20584589249314533], "isController": false}, {"data": ["API_04_Update_Booking", 673, 0, 0.0, 4.802377414561666, 1, 36, 4.0, 7.0, 10.0, 17.779999999999973, 1.1272276564384296, 0.8997692653549176, 0.753356859988443], "isController": true}, {"data": ["Submit login", 1781, 0, 0.0, 3.683885457608082, 1, 43, 3.0, 5.0, 6.0, 16.180000000000064, 3.0145310212337404, 15.503525777329239, 2.340382970586742], "isController": false}, {"data": ["WEB_02_Search_Product", 2239, 0, 0.0, 3.573916927199641, 0, 499, 3.0, 5.0, 6.0, 11.0, 3.756326953113859, 13.359493813867203, 1.9772301906809873], "isController": true}, {"data": ["API_03_Get_Booking", 675, 0, 0.0, 1.7348148148148128, 0, 52, 2.0, 3.0, 3.0, 5.0, 1.126233225381793, 0.4460988297811103, 0.2050552646814929], "isController": true}, {"data": ["WEB_05_Sign_In", 1781, 0, 0.0, 6.877035373385728, 1, 184, 6.0, 9.0, 11.0, 23.0, 3.0143779566207147, 27.06966921020674, 3.076196254559225], "isController": true}, {"data": ["Home page (with images & CSS)", 4516, 1, 0.022143489813994686, 11.586359610274535, 4, 578, 10.0, 15.0, 18.0, 41.82999999999993, 7.526177465131433, 432.97561472306387, 27.311408352207106], "isController": false}, {"data": ["Open registration form", 445, 0, 0.0, 5.32359550561798, 1, 190, 4.0, 7.0, 9.0, 36.320000000000164, 0.7636076601002127, 4.38568494373756, 0.18941049381391997], "isController": false}, {"data": ["Sign out", 1769, 0, 0.0, 2.308083663086491, 0, 71, 2.0, 3.0, 4.0, 10.0, 3.0146968602162265, 15.032267742445363, 1.4278593527391306], "isController": false}, {"data": ["PATCH partial update", 670, 0, 0.0, 1.6641791044776124, 0, 10, 2.0, 3.0, 3.0, 5.289999999999964, 1.1183441829410783, 0.44952682930645965, 0.3003316824194625], "isController": false}, {"data": ["Open sign-in form (new user)", 445, 0, 0.0, 1.5820224719101132, 0, 22, 1.0, 2.0, 3.0, 9.240000000000123, 0.7636260051549045, 2.9503014472643314, 0.18643213016477161], "isController": false}, {"data": ["API_02_Create_Booking", 677, 0, 0.0, 1.6957163958641066, 0, 23, 1.0, 3.0, 3.0, 6.220000000000027, 1.1289542581753298, 0.47904928439808564, 0.412000688920573], "isController": true}, {"data": ["Search keyword", 2239, 0, 0.0, 3.573916927199641, 0, 499, 3.0, 5.0, 6.0, 11.0, 3.756339556990164, 13.359538639945878, 1.9772368250248717], "isController": false}, {"data": ["Sign out new user", 445, 0, 0.0, 1.7483146067415714, 0, 11, 2.0, 2.0, 3.0, 4.0, 0.7636260051549045, 3.8076898264852956, 0.3616783325196569], "isController": false}, {"data": ["GET found booking", 1983, 0, 0.0, 1.7251638930912763, 0, 52, 2.0, 3.0, 3.0, 6.0, 3.314551432377635, 1.3281942751487203, 0.601733996800781], "isController": false}, {"data": ["Login as new user", 445, 0, 0.0, 2.817977528089886, 1, 35, 3.0, 4.0, 4.0, 9.54000000000002, 0.763627315549683, 3.8847981187097274, 0.6076608604535432], "isController": false}, {"data": ["API_05_Search_Bookings", 661, 0, 0.0, 6.841149773071101, 2, 60, 6.0, 9.0, 11.0, 19.75999999999999, 1.1156946676208868, 1.7086415225350067, 0.8231920651069446], "isController": true}, {"data": ["Add item to cart", 3568, 0, 0.0, 4.2530829596412465, 0, 827, 3.0, 7.0, 8.0, 17.309999999999945, 6.055668703326544, 28.075137633655803, 1.6012243826374744], "isController": false}, {"data": ["API_01_Auth_Token", 20, 0, 0.0, 4.1, 1, 8, 4.0, 6.900000000000002, 7.949999999999999, 8.0, 0.1754770783066462, 0.044897455582364555, 0.041984261899539375], "isController": true}, {"data": ["Open item", 4463, 0, 0.0, 4.45350660990365, 0, 647, 4.0, 6.0, 7.0, 16.0, 7.503690477391412, 26.682705847094862, 1.9177485114093757], "isController": false}, {"data": ["HC_02 Restful-Booker ping", 1, 0, 0.0, 6.0, 6, 6, 6.0, 6.0, 6.0, 6.0, 166.66666666666666, 38.899739583333336, 19.694010416666668], "isController": false}, {"data": ["Confirm order", 1769, 16, 0.9044657998869418, 4.944601469756928, 1, 147, 4.0, 6.0, 8.5, 24.299999999999955, 3.0132795519428752, 15.876030664782444, 0.76803316704794], "isController": false}, {"data": ["WEB_01_Home", 4516, 1, 0.022143489813994686, 11.587023914968992, 4, 578, 10.0, 15.0, 18.0, 41.82999999999993, 7.52598932762718, 432.96479130680325, 27.310725628443443], "isController": true}, {"data": ["HC_01 JPetStore home", 1, 0, 0.0, 34.0, 34, 34, 34.0, 34.0, 34.0, 34.0, 29.41176470588235, 158.8637408088235, 5.313648897058823], "isController": false}, {"data": ["Open sign-in form", 1781, 0, 0.0, 3.1925884334643415, 0, 153, 3.0, 5.0, 6.0, 12.0, 3.0143881604446605, 11.566969788311587, 0.7359346094835597], "isController": false}, {"data": ["PUT full update", 673, 0, 0.0, 3.145616641901932, 0, 35, 3.0, 5.0, 7.2999999999999545, 15.039999999999964, 1.123648032697657, 0.4472665445902942, 0.45055359074835294], "isController": false}, {"data": ["WEB_03_View_Product", 4481, 0, 0.0, 4.689355054675268, 1, 684, 4.0, 6.0, 7.0, 19.0, 7.518784376499647, 28.408988571124745, 1.9836963446601696], "isController": true}, {"data": ["Open category", 2264, 0, 0.0, 3.4545053003533526, 0, 290, 3.0, 5.0, 6.0, 16.34999999999991, 3.78685239638844, 13.530020924701184, 0.9947377371591583], "isController": false}, {"data": ["Create token", 20, 0, 0.0, 4.1, 1, 8, 4.0, 6.900000000000002, 7.949999999999999, 8.0, 0.17548939605324348, 0.04490060719331034, 0.04198720901664517], "isController": false}, {"data": ["WEB_04_View_Item", 4463, 0, 0.0, 4.45350660990365, 0, 647, 4.0, 6.0, 7.0, 16.0, 7.503665245403312, 26.682616123549035, 1.9177420627681683], "isController": true}, {"data": ["WEB_02_Browse_Category", 2264, 0, 0.0, 3.4545053003533526, 0, 290, 3.0, 5.0, 6.0, 16.34999999999991, 3.7868143925708857, 13.529885141102323, 0.9947277542426036], "isController": true}, {"data": ["Save new account", 445, 0, 0.0, 5.399999999999997, 2, 136, 5.0, 7.0, 8.0, 19.08000000000004, 0.7636181428806765, 3.750521702949969, 0.9678367282523269], "isController": false}, {"data": ["Submit payment & address", 1769, 0, 0.0, 2.888072357263997, 0, 140, 2.0, 4.0, 4.0, 9.299999999999955, 3.0132641537394966, 13.534289493413063, 2.551269552043109], "isController": false}, {"data": ["WEB_06_Add_To_Cart", 3568, 0, 0.0, 4.2530829596412465, 0, 827, 3.0, 7.0, 8.0, 17.309999999999945, 6.055658425562753, 28.075089984148022, 1.6012216650175406], "isController": true}, {"data": ["Open order form", 1769, 0, 0.0, 4.3776144714528025, 0, 694, 3.0, 6.0, 7.0, 21.0, 3.013105048185835, 16.075882243949945, 0.7356213496547449], "isController": false}]}, function(index, item){
        switch(index){
            // Errors pct
            case 3:
                item = item.toFixed(2) + '%';
                break;
            // Mean
            case 4:
            // Mean
            case 7:
            // Median
            case 8:
            // Percentile 1
            case 9:
            // Percentile 2
            case 10:
            // Percentile 3
            case 11:
            // Throughput
            case 12:
            // Kbytes/s
            case 13:
            // Sent Kbytes/s
                item = item.toFixed(2);
                break;
        }
        return item;
    }, [[0, 0]], 0, summaryTableHeader);

    // Create error table
    createTable($("#errorsTable"), {"supportsControllersDiscrimination": false, "titles": ["Type of error", "Number of errors", "% in errors", "% in all samples"], "items": [{"data": ["500", 16, 94.11764705882354, 0.039592200336533705], "isController": false}, {"data": ["Assertion failed", 1, 5.882352941176471, 0.0024745125210333565], "isController": false}]}, function(index, item){
        switch(index){
            case 2:
            case 3:
                item = item.toFixed(2) + '%';
                break;
        }
        return item;
    }, [[1, 1]]);

        // Create top5 errors by sampler
    createTable($("#top5ErrorsBySamplerTable"), {"supportsControllersDiscrimination": false, "overall": {"data": ["Total", 40412, 17, "500", 16, "Assertion failed", 1, "", "", "", "", "", ""], "isController": false}, "titles": ["Sample", "#Samples", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors", "Error", "#Errors"], "items": [{"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": ["Home page (with images & CSS)", 4516, 1, "Assertion failed", 1, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": ["Confirm order", 1769, 16, "500", 16, "", "", "", "", "", "", "", ""], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}, {"data": [], "isController": false}]}, function(index, item){
        return item;
    }, [[0, 0]], 0);

});
