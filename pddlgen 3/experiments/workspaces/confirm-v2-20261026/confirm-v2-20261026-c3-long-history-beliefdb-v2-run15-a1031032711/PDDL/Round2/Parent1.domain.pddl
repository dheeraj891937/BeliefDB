(define (domain blocksworld-c5)
  (:requirements :strips :typing :negative-preconditions)
  (:types block table crane)
  (:predicates
    (clear ?x)
    (flagged ?x)
    (handempty ?x)
    (heavy ?x)
    (heavy-capable ?x)
    (marked ?x)
    (on ?x1 ?x2)
    (ontable ?x1 ?x2)
    (sealed ?x1)
    (table-full ?x1)
    (holding ?c ?b)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (flagged ?t)) (not (sealed ?b))
                       (or (not (heavy ?b)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b) (not (clear ?b)) (not (ontable ?b ?t)) (not (table-full ?t)))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (flagged ?t)) (not (table-full ?t)))
    :effect (and (handempty ?c) (not (holding ?c ?b)) (clear ?b) (ontable ?b ?t) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (holding ?c ?b1) (clear ?b2) (not (marked ?b2)) (not (sealed ?b1))
                       (or (not (heavy ?b1)) (heavy-capable ?c)))
    :effect (and (handempty ?c) (not (holding ?c ?b1)) (clear ?b1) (not (clear ?b2)) (on ?b1 ?b2))
  )

  (:action unstack
    :parameters (?c - crane ?b1 - block ?b2 - block)
    :precondition (and (handempty ?c) (clear ?b1) (on ?b1 ?b2)
                       (or (not (heavy ?b1)) (heavy-capable ?c)))
    :effect (and (not (handempty ?c)) (holding ?c ?b1) (not (clear ?b1)) (clear ?b2) (not (on ?b1 ?b2)))
  )
)
