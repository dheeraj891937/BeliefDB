(define (domain crane-blocksworld-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?x1 - object)
    (flagged ?x1 - object)
    (handempty ?x1 - object)
    (heavy ?x1 - object)
    (heavy-capable ?x1 - object)
    (marked ?x1 - object)
    (on ?x1 ?x2 - object)
    (ontable ?x1 ?x2 - object)
    (sealed ?x1 - object)
    (table-full ?x1 - object)
    (holding ?c - crane ?b - block)
  )

  (:action heavy-crane-pickup-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy-capable ?c) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action light-crane-pickup-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)) (not (heavy-capable ?c)) (not (flagged ?t)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action heavy-crane-unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action light-crane-unstack
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (handempty ?c) (clear ?b) (on ?b ?under) (not (heavy ?b)) (not (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (on ?b ?under)) (clear ?under))
  )

  (:action put-down-to-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)) (not (flagged ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack-on-block
    :parameters (?c - crane ?b - block ?under - block)
    :precondition (and (holding ?c ?b) (clear ?under) (not (marked ?under)) (not (sealed ?b)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (on ?b ?under) (not (clear ?under)))
  )
)
