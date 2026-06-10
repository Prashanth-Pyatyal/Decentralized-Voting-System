import json

import os



from django.conf import settings

from django.shortcuts import redirect, render

from web3 import Web3, HTTPProvider



from .blockchain import CONTRACT_JSON_PATH, DATA_FILE_PATH, get_saved_contract_address



BLOCKCHAIN_URL = 'http://127.0.0.1:7545'



CANDIDATES = {

    "1": ("Basavaraj Bommai", "BJP", "bjp.png"),

    "2": ("Siddaramaiah", "Congress", "congress.png"),

    "3": ("H. D. Kumaraswamy", "JDS", "JDS_Party_Flag.png"),

}



VOTE_BUTTON_STYLE = (

    'display:inline-block;padding:8px 18px;background-color:#0066cc;color:white;'

    'text-decoration:none;border-radius:5px;font-weight:bold;border:none;cursor:pointer;'

)



_contract = None

_web3 = None





def _get_contract():

    global _contract, _web3

    if _contract is None:

        address = get_saved_contract_address()

        if not address:

            raise ConnectionError(

                'No voting contract found. Restart the server with Ganache running on port 7545.'

            )

        _web3 = Web3(HTTPProvider(BLOCKCHAIN_URL))

        if not _web3.is_connected():

            raise ConnectionError(

                f'Cannot connect to Ganache at {BLOCKCHAIN_URL}. Start Ganache on port 7545.'

            )

        _web3.eth.default_account = _web3.eth.accounts[0]

        with open(CONTRACT_JSON_PATH) as file:

            contract_abi = json.load(file)['abi']

        _contract = _web3.eth.contract(

            address=Web3.to_checksum_address(address),

            abi=contract_abi,

        )

    return _contract, _web3





def _tx_options():

    _, web3 = _get_contract()

    return {'from': web3.eth.accounts[0]}





def _aadhar_already_voted(aadhar):

    if not os.path.exists(DATA_FILE_PATH):

        open(DATA_FILE_PATH, 'w').close()

        return False

    with open(DATA_FILE_PATH, 'r') as file:

        file_contents = file.read().split('\n')

    return any(aadhar in line for line in file_contents if line.strip())





def saveVote(candidate, name, symbol, voter, aadhar):

    os.makedirs(os.path.dirname(DATA_FILE_PATH), exist_ok=True)

    with open(DATA_FILE_PATH, 'a') as file:

        file.write(f"{candidate}, {name}, {symbol}, {voter}, {aadhar}\n")



    contract, _ = _get_contract()

    msg = contract.functions.markVote(

        int(candidate), name, symbol, voter, aadhar

    ).transact(_tx_options())

    print("Vote Saved on Blockchain:", msg)

    return str(msg)





def getVote(candidate):

    contract, _ = _get_contract()

    return contract.functions.getCount(candidate).call(_tx_options())





def _build_vote_table():

    font = '<font size="" color="white">'

    headers = ['Candidate ID', 'Candidate Name', 'Party', 'Symbol', 'Cast Your Vote']

    output = '<table border=1 align=center width=100%><tr>'

    for header in headers:

        output += f"<th>{font}{header}</th>"

    output += "</tr>"

    for candidate_id in CANDIDATES:

        output += _candidate_table_row(candidate_id) + "</tr>"

    return output





def _candidate_table_row(candidate_id, vote_count=None, is_majority=False):

    name, party, symbol_file = CANDIDATES[candidate_id]

    font = '<font size="" color="white">'

    row_style = ' style="background-color:#2d5016;"' if is_majority else ''

    row = f'<tr{row_style}><td>{font}{candidate_id}</td>'

    row += f"<td>{font}{name}</td>"

    row += f"<td>{font}{party}</td>"

    row += f'<td><img src=/static/symbols/{symbol_file} height=100 width=100/></td>'

    if vote_count is not None:

        row += f'<td><font size=3 color=white><b>{vote_count}</b></font></td>'

    else:

        row += (

            f'<td><a href="SelectCandidate?t1={candidate_id}" style="{VOTE_BUTTON_STYLE}">'

            f'Click Here</a></td>'

        )

    return row





PARTY_COLORS = {
    "1": "#f59e0b",
    "2": "#a855f7",
    "3": "#22c55e",
}


def _count_registered_voters():
    if not os.path.exists(DATA_FILE_PATH):
        return 0
    with open(DATA_FILE_PATH, 'r') as file:
        return len([line for line in file.read().split('\n') if line.strip()])


def _get_election_stats():
    counts = {candidate_id: getVote(int(candidate_id)) for candidate_id in CANDIDATES}
    total_votes = sum(counts.values())
    registered_voters = _count_registered_voters()
    sorted_results = sorted(counts.items(), key=lambda item: item[1], reverse=True)
    max_votes = sorted_results[0][1] if sorted_results else 0
    second_votes = sorted_results[1][1] if len(sorted_results) > 1 else 0
    leading_margin = max_votes - second_votes if max_votes > 0 else 0
    leaders = [cid for cid, count in counts.items() if count == max_votes and max_votes > 0]

    if max_votes > 0:
        leader_id = leaders[0]
        leader_name, leader_party, leader_symbol = CANDIDATES[leader_id]
        leader_label = "Tie for Lead" if len(leaders) > 1 else "Currently Leading"
    else:
        leader_id = ""
        leader_name = "No votes yet"
        leader_party = "-"
        leader_symbol = ""
        leader_label = "Currently Leading"

    chart_labels = []
    chart_values = []
    chart_colors = []
    for candidate_id in CANDIDATES:
        name, party, _ = CANDIDATES[candidate_id]
        chart_labels.append(f"{name} - {party}")
        chart_values.append(counts[candidate_id])
        chart_colors.append(PARTY_COLORS[candidate_id])

    return {
        'total_votes': total_votes,
        'registered_voters': registered_voters,
        'num_candidates': len(CANDIDATES),
        'leading_margin': leading_margin,
        'leader_name': leader_name,
        'leader_party': leader_party,
        'leader_symbol': leader_symbol,
        'leader_votes': max_votes,
        'leader_label': leader_label,
        'is_tie': len(leaders) > 1,
        'chart_labels': json.dumps(chart_labels),
        'chart_values': json.dumps(chart_values),
        'chart_colors': json.dumps(chart_colors),
    }





def CastVote(request):

    if request.method == 'GET':

        return render(request, 'CastVote.html', {})





def CastVoteAction(request):

    if request.method != 'POST':

        return redirect('CastVote')



    voter = request.POST.get('t2', '').strip()

    aadhar = request.POST.get('t3', '').strip()



    if not voter or not aadhar:

        context = {'data': 'Please enter both Voter Name and Aadhar Number.'}

        return render(request, 'CastVote.html', context)



    if _aadhar_already_voted(aadhar):

        context = {'data': 'This Aadhar number has already voted! You can only vote once.'}

        return render(request, 'CastVote.html', context)



    request.session['voter_name'] = voter

    request.session['aadhar'] = aadhar

    context = {'data': _build_vote_table()}

    return render(request, 'Vote.html', context)





def SelectCandidate(request):

    if request.method != 'GET':

        return redirect('CastVote')



    candidate_id = request.GET.get('t1', '')

    voter = request.session.get('voter_name', '')

    aadhar = request.session.get('aadhar', '')



    if not voter or not aadhar:

        return redirect('CastVote')



    if candidate_id not in CANDIDATES:

        context = {'data': 'Invalid candidate selection. Please start again.'}

        return render(request, 'CastVote.html', context)



    if _aadhar_already_voted(aadhar):

        request.session.flush()

        context = {'data': 'This Aadhar number has already voted! You can only vote once.'}

        return render(request, 'CastVote.html', context)



    name, symbol, _ = CANDIDATES[candidate_id]

    try:

        saveVote(candidate_id, name, symbol, voter, aadhar)

    except Exception as e:

        context = {'data': f'Error saving vote: {str(e)}'}

        return render(request, 'CastVote.html', context)



    request.session.flush()

    return render(request, 'ThankYou.html', {})





def AdminLogin(request):

    if request.method == 'POST':

        username = request.POST.get('username', False)

        password = request.POST.get('password', False)

        if username == 'admin' and password == 'admin':

            context = {'data': 'Welcome Admin'}

            return render(request, "AdminScreen.html", context)

        context = {'data': 'Invalid username or password'}

        return render(request, 'Admin.html', context)





def index(request):

    if request.method == 'GET':

        return render(request, 'index.html', {})





def ViewCount(request):

    if request.method == 'GET':

        try:

            context = _get_election_stats()

        except Exception as e:

            context = {'error': str(e)}

        return render(request, 'ViewCount.html', context)





def Admin(request):

    if request.method == 'GET':

        return render(request, 'Admin.html', {})





def Vote(request):

    return redirect('CastVote')





def ViewCountAction(request):

    return ViewCount(request)

